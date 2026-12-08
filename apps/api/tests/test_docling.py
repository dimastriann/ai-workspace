"""Tests for the optional Docling conversion path."""

import uuid
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings as app_settings
from app.models.database import Document, DocumentConversion, Workspace
from app.services.docling_service import DoclingError, docling_service
from app.services.markdown_converter import ConversionOutput
from app.services.settings_service import settings_service
from app.tasks.conversion import process_conversion


def _client(handler: Any) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def _success_handler(request: httpx.Request) -> httpx.Response:
    assert request.url.path == "/v1/convert/file"
    return httpx.Response(
        200,
        json={
            "status": "success",
            "document": {"md_content": "# Docling output\n\nHigh fidelity."},
        },
    )


async def test_docling_service_returns_markdown(monkeypatch) -> None:
    monkeypatch.setattr(app_settings, "docling_url", "http://docling:5001")
    monkeypatch.setattr(docling_service, "_client", _client(_success_handler))

    markdown = await docling_service.convert_markdown("report.pdf", b"%PDF-1.4")

    assert markdown.startswith("# Docling output")


async def test_docling_service_rejects_failures(monkeypatch) -> None:
    monkeypatch.setattr(app_settings, "docling_url", "http://docling:5001")

    def error_status(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, request=request)

    monkeypatch.setattr(docling_service, "_client", _client(error_status))
    with pytest.raises(DoclingError):
        await docling_service.convert_markdown("report.pdf", b"data")

    def failed_status(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"status": "failure", "document": {}}, request=request
        )

    monkeypatch.setattr(docling_service, "_client", _client(failed_status))
    with pytest.raises(DoclingError):
        await docling_service.convert_markdown("report.pdf", b"data")


async def _seed_conversion(
    db: AsyncSession, tmp_path: Path, *, include_images: bool = False
) -> tuple[Document, DocumentConversion]:
    workspace = Workspace(id=uuid.uuid4(), name="Docling")
    db.add(workspace)
    await db.commit()
    document = Document(
        id=uuid.uuid4(),
        workspace_id=workspace.id,
        filename="report.pdf",
        document_type="pdf",
        size_bytes=8,
        status="completed",
    )
    db.add(document)
    await db.commit()
    conversion = DocumentConversion(
        id=uuid.uuid4(),
        document_id=document.id,
        status="pending",
        format="markdown",
        include_images=include_images,
    )
    db.add(conversion)
    await db.commit()

    source_dir = tmp_path / str(workspace.id)
    source_dir.mkdir(parents=True, exist_ok=True)
    (source_dir / f"{document.id}_report.pdf").write_bytes(b"%PDF-1.4")
    return document, conversion


@pytest.fixture(autouse=True)
def uploads_root(monkeypatch, tmp_path: Path):
    monkeypatch.setattr("app.services.storage.UPLOADS_ROOT", tmp_path)
    monkeypatch.setattr(app_settings, "docling_url", "http://docling:5001")
    return tmp_path


async def test_conversion_uses_docling_when_enabled(
    db_session: AsyncSession, tmp_path: Path, monkeypatch
) -> None:
    document, conversion = await _seed_conversion(db_session, tmp_path)
    await settings_service.set("features.docling", True, db_session)
    monkeypatch.setattr(docling_service, "_client", _client(_success_handler))

    def local_unexpected(*args: Any, **kwargs: Any) -> ConversionOutput:
        raise AssertionError("local converter should not run")

    monkeypatch.setattr("app.tasks.conversion.convert_document", local_unexpected)

    await process_conversion(db_session, {"conversion_id": str(conversion.id)})

    refreshed = await db_session.get(DocumentConversion, conversion.id)
    assert refreshed is not None
    assert refreshed.status == "completed"
    markdown_path = (
        tmp_path
        / str(document.workspace_id)
        / "converted"
        / str(document.id)
        / "document.md"
    )
    assert "Docling output" in markdown_path.read_text(encoding="utf-8")


async def test_conversion_falls_back_when_docling_fails(
    db_session: AsyncSession, tmp_path: Path, monkeypatch
) -> None:
    document, conversion = await _seed_conversion(db_session, tmp_path)
    await settings_service.set("features.docling", True, db_session)

    def error_status(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, request=request)

    monkeypatch.setattr(docling_service, "_client", _client(error_status))
    monkeypatch.setattr(
        "app.tasks.conversion.convert_document",
        lambda *args, **kwargs: ConversionOutput("local markdown", 0),
    )

    await process_conversion(db_session, {"conversion_id": str(conversion.id)})

    refreshed = await db_session.get(DocumentConversion, conversion.id)
    assert refreshed is not None
    assert refreshed.status == "completed"
    markdown_path = (
        tmp_path
        / str(document.workspace_id)
        / "converted"
        / str(document.id)
        / "document.md"
    )
    assert markdown_path.read_text(encoding="utf-8") == "local markdown"


async def test_conversion_skips_docling_when_images_requested(
    db_session: AsyncSession, tmp_path: Path, monkeypatch
) -> None:
    _document, conversion = await _seed_conversion(
        db_session, tmp_path, include_images=True
    )
    await settings_service.set("features.docling", True, db_session)

    async def must_not_run(filename: str, data: bytes) -> str:
        raise AssertionError("docling must not run for image extraction")

    monkeypatch.setattr(docling_service, "convert_markdown", must_not_run)
    monkeypatch.setattr(
        "app.tasks.conversion.convert_document",
        lambda *args, **kwargs: ConversionOutput("local with images", 1),
    )

    await process_conversion(db_session, {"conversion_id": str(conversion.id)})

    refreshed = await db_session.get(DocumentConversion, conversion.id)
    assert refreshed is not None
    assert refreshed.status == "completed"


async def test_conversion_skips_docling_when_flag_off(
    db_session: AsyncSession, tmp_path: Path, monkeypatch
) -> None:
    _document, conversion = await _seed_conversion(db_session, tmp_path)

    async def must_not_run(filename: str, data: bytes) -> str:
        raise AssertionError("docling must not run while the flag is off")

    monkeypatch.setattr(docling_service, "convert_markdown", must_not_run)
    monkeypatch.setattr(
        "app.tasks.conversion.convert_document",
        lambda *args, **kwargs: ConversionOutput("local default", 0),
    )

    await process_conversion(db_session, {"conversion_id": str(conversion.id)})

    refreshed = await db_session.get(DocumentConversion, conversion.id)
    assert refreshed is not None
    assert refreshed.status == "completed"
