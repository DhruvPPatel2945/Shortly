import pytest

from app.utils.short_code import ALPHABET, generate_short_code
from app.utils.validate_url import validate_url


def test_short_code_is_seven_url_safe_characters():
    code = generate_short_code()

    assert len(code) == 7
    assert set(code) <= set(ALPHABET)
    assert len(set(ALPHABET)) == 64


def test_short_codes_do_not_repeat():
    assert len({generate_short_code() for _ in range(500)}) == 500


@pytest.mark.parametrize('value', [
    'http://example.com',
    'https://example.com/a/b?c=d#e',
    'HTTPS://EXAMPLE.COM',
])
def test_validate_url_accepts_http_and_https(value):
    assert validate_url(value) is True


@pytest.mark.parametrize('value', [
    '', 'example.com', 'ftp://example.com', 'javascript:alert(1)', 'http://', None, 42,
])
def test_validate_url_rejects_everything_else(value):
    assert validate_url(value) is False
