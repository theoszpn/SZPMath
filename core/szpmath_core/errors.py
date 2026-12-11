"""Errors that cross the engine protocol."""


class InvalidInput(Exception):
    """The input is not usable. Carries an i18n key and the path of the faulty field."""

    def __init__(self, message_key: str, field: str | None = None, params: dict | None = None):
        super().__init__(message_key)
        self.message_key = message_key
        self.field = field
        self.params = params or {}
