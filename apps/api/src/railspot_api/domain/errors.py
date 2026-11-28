"""Errors raised by the railway domain."""


class DomainError(ValueError):
    """A value breaks a rule of the railway domain; the message says which rule and why."""
