"""Fail-closed error contract for deep-research search sources."""

from __future__ import annotations


class SearchSourceError(RuntimeError):
    """A search source could not run (or answer) a search — fail-closed.

    A source's ``search()`` returns ``[]`` only when the search genuinely ran
    and found nothing. Anything that prevents that — missing credentials,
    request error, non-200 HTTP status, unparsable response — raises this error
    instead of masquerading as "no results".
    """
