"""Errors shared by the AI brain and its providers.

Kept in one small module so a provider can raise the API's own error type
without importing ``brain`` (which imports providers) and creating a cycle.
"""


class BrainError(Exception):
    """A provider failure that is safe to report as an outage.

    The message is for logs only. It is never sent to a client, so a
    provider's raw error text cannot leak through the API.
    """


class AIProviderError(BrainError):
    """A provider failure whose message has already been scrubbed."""
