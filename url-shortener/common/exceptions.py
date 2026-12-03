class LinkRepositoryError(RuntimeError):
    """The storage adapter could not complete a repository operation."""


class DatabaseUnavailableError(LinkRepositoryError):
    """A database connection could not be obtained or was lost."""


class IdGenerationUnavailableError(RuntimeError):
    """The ID generator cannot safely generate an ID at the moment."""
