from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

REDACTED = "***"

_SENSITIVE_KEYS = {
    "authorization",
    "password",
    "pairingcode",
    "privatekey",
    "secret",
    "signature",
    "x-identity",
    "x-signature",
}


def is_sensitive_key(key: Any) -> bool:
    if not isinstance(key, str):
        return False
    normalized = key.lower()
    return normalized in _SENSITIVE_KEYS or normalized.endswith("token")


def sanitize(data: Any) -> Any:
    """
    Returns a copy of the data with tokens and other secrets replaced by "***".
    The original object is not changed.
    """
    if isinstance(data, dict):
        return {
            key: REDACTED if is_sensitive_key(key) else sanitize(value)
            for key, value in data.items()
        }
    if isinstance(data, (list, tuple)):
        return [sanitize(item) for item in data]
    return data


def sanitize_url(url: Any) -> Any:
    """
    Returns the URL with the values of sensitive query parameters replaced by "***".
    """
    if not isinstance(url, str) or "?" not in url:
        return url
    parts = urlsplit(url)
    query = [
        (key, REDACTED if is_sensitive_key(key) else value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
    ]
    return urlunsplit(
        (
            parts.scheme,
            parts.netloc,
            parts.path,
            urlencode(query, safe="*"),
            parts.fragment,
        )
    )
