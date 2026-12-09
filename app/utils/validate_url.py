'''URL validation with the same rule as src/utils/validateUrl.js: parse it,
and accept only http and https.'''

from urllib.parse import urlsplit

ALLOWED_SCHEMES = frozenset({'http', 'https'})


def validate_url(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = urlsplit(value)
        _ = parsed.port  # raises ValueError on a malformed port
    except ValueError:
        return False
    return parsed.scheme in ALLOWED_SCHEMES and bool(parsed.netloc)
