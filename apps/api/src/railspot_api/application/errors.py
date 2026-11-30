"""Errors the use cases report to the HTTP layer."""


class NotFoundError(LookupError):
    """The requested resource does not exist."""

    def __init__(self, *, resource: str, identifier: str) -> None:
        """Name the resource kind and the identifier that was not found."""
        super().__init__(f"{resource} {identifier!r} not found")
        self.resource = resource
        self.identifier = identifier


class UnavailableError(RuntimeError):
    """A dependency the use case needs cannot serve it now (for example the database)."""


class InvalidQueryError(ValueError):
    """The query is well-formed but cannot be answered as asked."""

    problem_type = "about:blank"
    """The RFC 9457 type of the problem: a URI clients can act on, beyond the English detail."""
