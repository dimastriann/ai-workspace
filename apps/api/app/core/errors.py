"""Application-level errors that routers map to HTTP responses."""


class UploadError(Exception):
    """Base class for upload validation failures."""


class UnsupportedFileTypeError(UploadError):
    """The uploaded file type is not allowed."""


class FileTooLargeError(UploadError):
    """The uploaded file exceeds the configured size limit."""


class WorkspaceNotFoundError(UploadError):
    """The target workspace does not exist."""


class DocumentNotFoundError(Exception):
    """The requested document does not exist."""


class FolderNotFoundError(Exception):
    """The requested folder does not exist."""


class FolderConflictError(Exception):
    """A folder operation conflicts with existing structure or names."""


class WorkflowNotFoundError(Exception):
    """The requested workflow does not exist."""


class WorkflowValidationError(Exception):
    """A workflow definition is invalid."""


class McpServerNotFoundError(Exception):
    """The requested MCP server does not exist."""


class McpValidationError(Exception):
    """An MCP server configuration is invalid."""


class WorkspaceValidationError(Exception):
    """A workspace membership operation is invalid."""


class ProjectNotFoundError(Exception):
    """The requested chat project does not exist."""


class ProjectValidationError(Exception):
    """A chat project configuration is invalid."""


class ChatSessionNotFoundError(Exception):
    """The requested chat session does not exist."""


class ChatValidationError(Exception):
    """A chat operation cannot be performed."""
