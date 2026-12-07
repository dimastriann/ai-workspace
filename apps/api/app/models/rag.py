"""RAG administration schemas."""

from pydantic import BaseModel


class ReindexResponse(BaseModel):
    """A queued semantic reindex job."""

    job_id: str
    status: str


class ReindexStatus(BaseModel):
    """Progress of a semantic reindex job."""

    job_id: str
    status: str
    error: str | None = None
