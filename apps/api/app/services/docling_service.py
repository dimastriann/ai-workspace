"""Optional client for a docling-serve conversion service.

Docling produces higher-fidelity Markdown for PDFs and DOCX files than
the local converter. The service is optional: any failure falls back to
the local pipeline, and the URL being empty disables the integration.
"""

import mimetypes

import httpx

from app.config import settings as app_settings


class DoclingError(Exception):
    """Docling conversion failed or is unavailable."""


class DoclingService:
    def __init__(self) -> None:
        self._client: httpx.AsyncClient | None = None

    def set_client(self, client: httpx.AsyncClient | None) -> None:
        """Replace the HTTP client (used by tests)."""
        self._client = client

    @property
    def configured(self) -> bool:
        return bool(app_settings.docling_url)

    async def convert_markdown(self, filename: str, data: bytes) -> str:
        """Convert one document to Markdown through docling-serve."""
        if not self.configured:
            raise DoclingError("Docling is not configured")

        url = f"{app_settings.docling_url.rstrip('/')}/v1/convert/file"
        headers: dict[str, str] = {}
        if app_settings.docling_api_key:
            headers["X-Api-Key"] = app_settings.docling_api_key
        mime = mimetypes.guess_type(filename)[0] or "application/octet-stream"

        client = self._client or httpx.AsyncClient(
            timeout=app_settings.docling_timeout_seconds
        )
        try:
            response = await client.post(
                url,
                files={"files": (filename, data, mime)},
                data={"to_formats": "md"},
                headers=headers,
            )
        except httpx.HTTPError as exc:
            raise DoclingError(f"Docling request failed: {exc}") from exc

        if response.status_code != 200:
            raise DoclingError(f"Docling returned HTTP {response.status_code}")
        try:
            payload = response.json()
        except ValueError as exc:
            raise DoclingError("Docling returned invalid JSON") from exc

        status = payload.get("status")
        if status not in {"success", "partial_success"}:
            raise DoclingError(f"Docling conversion failed: {status}")
        document = payload.get("document") or {}
        markdown = str(document.get("md_content") or "")
        if not markdown.strip():
            raise DoclingError("Docling returned empty markdown")
        return markdown


docling_service = DoclingService()
