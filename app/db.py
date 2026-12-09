'''Database access: one lazily created asyncpg pool.

The Node version exported a pg Pool at import time and let the driver open
connections on first query, so the process started even when Postgres was
unreachable. This module keeps that behaviour and adds the retry Neon needs
after it scales to zero.
'''

from __future__ import annotations

import asyncio
import logging
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import asyncpg

from .config import get_settings

logger = logging.getLogger(__name__)

_pool: asyncpg.Pool | None = None
_lock = asyncio.Lock()

CONNECT_ATTEMPTS = 3
CONNECT_BACKOFF_SECONDS = 0.5

# libpq's sslmode= is not understood by asyncpg, but every Neon DSN carries one.
_SSL_MODES = {
    'disable': False,
    'allow': True,
    'prefer': True,
    'require': True,
    'verify-ca': True,
    'verify-full': True,
}
_UNSUPPORTED_DSN_PARAMS = {'sslmode', 'channel_binding'}

_FAULTY_CONNECTION = (
    asyncpg.exceptions.InterfaceError,
    ConnectionResetError,
    asyncio.TimeoutError,
)

# Wrong credentials or a missing database will fail the same way on every
# attempt, so retrying only delays the error the operator needs to see.
_NON_RETRYABLE = (
    asyncpg.exceptions.InvalidPasswordError,
    asyncpg.exceptions.InvalidAuthorizationSpecificationError,
    asyncpg.exceptions.InvalidCatalogNameError,
)


def _normalise_dsn(dsn: str) -> tuple[str, bool | None]:
    '''Split a libpq-style URL into an asyncpg-friendly DSN plus an ssl flag.'''
    parts = urlsplit(dsn)
    params = parse_qsl(parts.query, keep_blank_values=True)
    sslmode = dict(params).get('sslmode')
    clean_query = [(k, v) for k, v in params if k not in _UNSUPPORTED_DSN_PARAMS]
    ssl = _SSL_MODES.get(sslmode.lower()) if sslmode else None
    clean = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(clean_query), parts.fragment))
    return clean, ssl


async def init_pool() -> asyncpg.Pool:
    '''Return the shared pool, creating it on first use and retrying a cold Neon.'''
    global _pool
    if _pool is not None:
        return _pool

    async with _lock:
        if _pool is not None:
            return _pool

        dsn, ssl = _normalise_dsn(get_settings().database_url)
        kwargs = {
            'min_size': 1,
            'max_size': 5,
            'command_timeout': 30,
            # Neon's -pooler endpoint runs PgBouncer in transaction mode, where
            # asyncpg's named prepared statements are not reusable.
            'statement_cache_size': 0,
        }
        if ssl is not None:
            kwargs['ssl'] = ssl

        last_error = None
        for attempt in range(1, CONNECT_ATTEMPTS + 1):
            try:
                _pool = await asyncpg.create_pool(dsn, **kwargs)
                logger.info('Connected to the database')
                return _pool
            except _NON_RETRYABLE as exc:
                raise RuntimeError('Could not connect to the database') from exc
            except (TimeoutError, OSError, asyncpg.PostgresError) as exc:
                last_error = exc
                logger.warning('Connection attempt %s/%s failed: %s', attempt, CONNECT_ATTEMPTS, exc)
                if attempt < CONNECT_ATTEMPTS:
                    await asyncio.sleep(CONNECT_BACKOFF_SECONDS * attempt)

        raise RuntimeError('Could not connect to the database') from last_error


async def close_pool() -> None:
    global _pool
    pool, _pool = _pool, None
    if pool is not None:
        await pool.close()


async def _run(method: str, query: str, *args):
    '''Run one query, rebuilding the pool once if the connection was dropped.'''
    pool = await init_pool()
    try:
        return await getattr(pool, method)(query, *args)
    except _FAULTY_CONNECTION:
        logger.info('Connection was closed by the server; reconnecting')
        await close_pool()
        pool = await init_pool()
        return await getattr(pool, method)(query, *args)


async def fetchrow(query: str, *args):
    return await _run('fetchrow', query, *args)


async def fetch(query: str, *args):
    return await _run('fetch', query, *args)


async def execute(query: str, *args):
    return await _run('execute', query, *args)
