'''End-to-end tests against a real PostgreSQL database.

They are skipped unless TEST_DATABASE_URL points at a database you are happy
to write to; the tests create the schema if needed and delete only the rows
they created (URLs starting with https://integration.test/).

    docker compose up -d
    set TEST_DATABASE_URL=postgresql://shortly:shortly@localhost:55432/shortly
    pytest
'''

import os
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app import db
from app.config import get_settings
from app.main import app

TEST_DATABASE_URL = os.getenv('TEST_DATABASE_URL')
SCHEMA_PATH = Path(__file__).resolve().parent.parent / 'sql' / 'schema.sql'
MARKER = 'https://integration.test/'

pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason='set TEST_DATABASE_URL to run the database integration tests',
)


@pytest.fixture
async def client(monkeypatch):
    monkeypatch.setenv('DATABASE_URL', TEST_DATABASE_URL)
    monkeypatch.setenv('BASE_URL', 'http://testserver')
    get_settings.cache_clear()

    pool = await db.init_pool()
    async with pool.acquire() as connection:
        await connection.execute(SCHEMA_PATH.read_text(encoding='utf-8'))
        await connection.execute('DELETE FROM urls WHERE long_url LIKE $1', MARKER + '%')

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url='http://testserver') as http_client:
        yield http_client

    async with pool.acquire() as connection:
        await connection.execute('DELETE FROM urls WHERE long_url LIKE $1', MARKER + '%')
    await db.close_pool()
    get_settings.cache_clear()


async def test_shorten_redirect_and_stats_round_trip(client):
    created = await client.post('/api/shorten', json={'longUrl': MARKER + 'page?a=1'})
    assert created.status_code == 201
    short_code = created.json()['shortCode']
    assert created.json()['shortUrl'] == 'http://testserver/' + short_code

    redirected = await client.get('/' + short_code, headers={'referer': 'https://ref.example.com'})
    assert redirected.status_code == 302
    assert redirected.headers['location'] == MARKER + 'page?a=1'

    await client.get('/' + short_code)

    stats = await client.get('/api/stats/' + short_code)
    assert stats.status_code == 200
    body = stats.json()
    assert body['shortCode'] == short_code
    assert body['longUrl'] == MARKER + 'page?a=1'
    assert body['totalClicks'] == 2
    assert body['clicksPerDay'][0]['clicks'] == 2
    assert {row['referrer'] for row in body['topReferrers']} == {'direct', 'https://ref.example.com'}
    assert body['createdAt'].endswith('Z')


async def test_unknown_code_is_404_in_the_database(client):
    assert (await client.get('/nosuchcode')).status_code == 404
    assert (await client.get('/api/stats/nosuchcode')).status_code == 404
