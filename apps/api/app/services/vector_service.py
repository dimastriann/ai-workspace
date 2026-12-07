"""Optional semantic indexing and search backed by Qdrant.

Embeddings come from the configured OpenAI-compatible gateway; chunks are
upserted per document with workspace filters applied at query time. Every
operation degrades gracefully: when the feature is off or Qdrant is
unreachable, callers fall back to lexical retrieval.
"""

import asyncio
from typing import Any
from uuid import UUID

from sqlalchemy import select

from app.config import settings as app_settings
from app.services.agent_provider import openai_client
from app.services.settings_service import settings_service

COLLECTION = "document_chunks"


class VectorService:
    def __init__(self) -> None:
        self._qdrant: Any | None = None
        self._embedder: Any | None = None

    def set_qdrant(self, client: Any | None) -> None:
        """Replace the Qdrant client (used by tests)."""
        self._qdrant = client

    def set_embedder(self, embedder: Any | None) -> None:
        """Replace the embedding function (used by tests)."""
        self._embedder = embedder

    async def enabled(self, db: Any) -> bool:
        return bool(await settings_service.get("features.vector_rag", db))

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if self._embedder is not None:
            result = self._embedder(texts)
            if asyncio.iscoroutine(result):
                result = await result
            return result
        client = openai_client()
        response = await client.embeddings.create(
            model=app_settings.embedding_model, input=texts
        )
        return [item.embedding for item in response.data]

    async def index_chunks(
        self,
        workspace_id: UUID,
        document_id: UUID,
        chunks: list[tuple[UUID, str]],
        db: Any,
        project_id: UUID | None = None,
    ) -> bool:
        """Embed and upsert document chunks. Returns whether it succeeded."""
        if not chunks or not await self.enabled(db):
            return False
        payload: dict[str, str] = {
            "workspace_id": str(workspace_id),
            "document_id": str(document_id),
        }
        if project_id is not None:
            payload["project_id"] = str(project_id)
        try:
            vectors = await self.embed([content for _, content in chunks])
            client = await self._qdrant_client()
            await self._ensure_collection(client)
            await client.delete(
                COLLECTION,
                points_selector=self._document_filter(document_id),
            )
            await client.upsert(
                COLLECTION,
                points=[
                    {
                        "id": str(chunk_id),
                        "vector": vector,
                        "payload": payload,
                    }
                    for (chunk_id, _), vector in zip(chunks, vectors, strict=True)
                ],
            )
            return True
        except Exception:
            return False

    async def reindex(
        self, db: Any, workspace_id: UUID | None = None
    ) -> dict[str, int]:
        """Embed every completed document's chunks. Returns counts.

        Used to backfill the vector index for documents ingested before the
        feature was enabled, or after the embedding model changed.
        """
        from app.models.database import Document, DocumentChunk

        statement = select(
            Document.id, Document.workspace_id, Document.project_id
        ).where(Document.status == "completed")
        if workspace_id is not None:
            statement = statement.where(Document.workspace_id == workspace_id)
        documents = (await db.execute(statement)).all()

        indexed_docs = 0
        indexed_chunks = 0
        for document_id, document_workspace, project_id in documents:
            chunk_rows = (
                await db.execute(
                    select(DocumentChunk.id, DocumentChunk.content).where(
                        DocumentChunk.document_id == document_id
                    )
                )
            ).all()
            if not chunk_rows:
                continue
            indexed = await self.index_chunks(
                document_workspace,
                document_id,
                [(row.id, row.content) for row in chunk_rows],
                db,
                project_id=project_id,
            )
            if indexed:
                indexed_docs += 1
                indexed_chunks += len(chunk_rows)

        if documents and indexed_docs == 0:
            raise RuntimeError(
                "Reindex failed: no documents could be embedded; verify the "
                "embedding model key and Qdrant availability"
            )

        return {
            "documents": indexed_docs,
            "chunks": indexed_chunks,
            "skipped": len(documents) - indexed_docs,
        }

    async def remove_document(self, document_id: UUID) -> None:
        """Best-effort removal of a document's points."""
        try:
            client = await self._qdrant_client()
            await client.delete(
                COLLECTION,
                points_selector=self._document_filter(document_id),
            )
        except Exception:
            pass

    async def search(
        self,
        workspace_id: UUID,
        query: str,
        limit: int,
        project_id: UUID | None = None,
    ) -> list[tuple[str, float]] | None:
        """Return (chunk_id, score) hits, or None when unavailable."""
        must: list[dict[str, Any]] = [
            {
                "key": "workspace_id",
                "match": {"value": str(workspace_id)},
            }
        ]
        if project_id is not None:
            must.append({"key": "project_id", "match": {"value": str(project_id)}})
        try:
            vectors = await self.embed([query])
            client = await self._qdrant_client()
            response = await client.query_points(
                COLLECTION,
                query=vectors[0],
                query_filter={"must": must},
                limit=limit,
                with_payload=False,
            )
            return [(str(point.id), float(point.score)) for point in response.points]
        except Exception:
            return None

    async def _qdrant_client(self) -> Any:
        if self._qdrant is None:
            from qdrant_client import AsyncQdrantClient

            self._qdrant = AsyncQdrantClient(
                url=app_settings.qdrant_url,
                check_compatibility=False,
            )
        return self._qdrant

    @staticmethod
    async def _ensure_collection(client: Any) -> None:
        """Create the collection, recreating it when the vector size changed."""
        from qdrant_client import models

        size = app_settings.embedding_dimension
        if await client.collection_exists(COLLECTION):
            current = await VectorService._collection_size(client)
            if current is None or current == size:
                # Unknown size: never destroy an index we cannot inspect.
                return
            # The embedding model/dimension changed; stale vectors are useless.
            await client.delete_collection(COLLECTION)
        await client.create_collection(
            collection_name=COLLECTION,
            vectors_config=models.VectorParams(
                size=size,
                distance=models.Distance.COSINE,
            ),
        )

    @staticmethod
    async def _collection_size(client: Any) -> int | None:
        try:
            info = await client.get_collection(COLLECTION)
            vectors = info.config.params.vectors
            if isinstance(vectors, dict):
                vectors = next(iter(vectors.values()))
            return int(vectors.size)
        except Exception:
            return None

    @staticmethod
    def _document_filter(document_id: UUID) -> dict[str, Any]:
        return {
            "must": [
                {
                    "key": "document_id",
                    "match": {"value": str(document_id)},
                }
            ]
        }


vector_service = VectorService()
