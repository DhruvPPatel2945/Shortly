'''Creating short links, resolving them, and recording clicks.'''

import logging

import asyncpg

from .. import db
from ..config import get_settings
from ..utils.short_code import generate_short_code

logger = logging.getLogger(__name__)

INSERT_URL = '''
INSERT INTO urls (short_code, long_url)
VALUES ($1, $2)
RETURNING short_code, long_url, created_at;
'''

FIND_URL = '''
SELECT id, long_url
FROM urls
WHERE short_code = $1;
'''

INSERT_CLICK = '''
INSERT INTO clicks (url_id, referrer)
VALUES ($1, $2);
'''

# short_code is UNIQUE, so a generated code can collide with an existing one.
# Regenerating a handful of times costs nothing and turns a 500 into a 201.
MAX_CODE_ATTEMPTS = 5


async def create_short_url(long_url: str) -> dict[str, str]:
    base_url = get_settings().base_url.rstrip('/')
    last_error: Exception | None = None

    for _ in range(MAX_CODE_ATTEMPTS):
        short_code = generate_short_code()
        try:
            row = await db.fetchrow(INSERT_URL, short_code, long_url)
        except asyncpg.UniqueViolationError as exc:
            last_error = exc
            logger.warning('Short code %s is taken, generating another one', short_code)
            continue

        code = row['short_code']
        return {'shortCode': code, 'shortUrl': base_url + '/' + code}

    raise last_error if last_error is not None else RuntimeError('Could not create short URL')


async def find_url(short_code: str):
    return await db.fetchrow(FIND_URL, short_code)


async def record_click(url_id: int, referrer: str | None) -> None:
    await db.execute(INSERT_CLICK, url_id, referrer or None)
