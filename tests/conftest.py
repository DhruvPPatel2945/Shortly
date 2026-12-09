from datetime import UTC, datetime

import asyncpg
import pytest
from httpx import ASGITransport, AsyncClient

from app import db
from app.main import app


class FakePool:
    '''Just enough of asyncpg.Pool to exercise the routes without a database.'''

    def __init__(self):
        self.urls = {}
        self.clicks = []
        self._next_url_id = 1

    async def close(self):
        return None

    def add_url(self, short_code, long_url):
        row = {
            'id': self._next_url_id,
            'short_code': short_code,
            'long_url': long_url,
            'created_at': datetime.now(UTC),
        }
        self.urls[row['id']] = row
        self._next_url_id += 1
        return row

    async def fetchrow(self, query, *args):
        q = ' '.join(query.split()).lower()
        if q.startswith('insert into urls'):
            short_code, long_url = args
            if any(row['short_code'] == short_code for row in self.urls.values()):
                raise asyncpg.UniqueViolationError(
                    'duplicate key value violates unique constraint "urls_short_code_key"'
                )
            return self.add_url(short_code, long_url)
        if q.startswith('select id, long_url'):
            for row in self.urls.values():
                if row['short_code'] == args[0]:
                    return {'id': row['id'], 'long_url': row['long_url']}
            return None
        raise AssertionError('Unexpected query: ' + q)

    async def execute(self, query, *args):
        q = ' '.join(query.split()).lower()
        if q.startswith('insert into clicks'):
            url_id, referrer = args
            self.clicks.append({
                'url_id': url_id,
                'referrer': referrer,
                'clicked_at': datetime.now(UTC),
            })
            return 'INSERT 0 1'
        raise AssertionError('Unexpected query: ' + q)

    async def fetch(self, query, *args):
        q = ' '.join(query.split()).lower()
        if 'count(c.id)' in q:
            for row in self.urls.values():
                if row['short_code'] == args[0]:
                    clicks = sum(1 for c in self.clicks if c['url_id'] == row['id'])
                    return [dict(row, total_clicks=clicks)]
            return []
        if 'coalesce' in q:
            counts = {}
            for click in self.clicks:
                if click['url_id'] == args[0]:
                    key = click['referrer'] or 'direct'
                    counts[key] = counts.get(key, 0) + 1
            ranked = sorted(counts.items(), key=lambda item: item[1], reverse=True)[:10]
            return [{'referrer': key, 'clicks': value} for key, value in ranked]
        if 'date(clicked_at)' in q:
            counts = {}
            for click in self.clicks:
                if click['url_id'] == args[0]:
                    day = click['clicked_at'].date().isoformat()
                    counts[day] = counts.get(day, 0) + 1
            return [{'date': day, 'clicks': n} for day, n in sorted(counts.items(), reverse=True)]
        raise AssertionError('Unexpected query: ' + q)


@pytest.fixture
def fake_pool(monkeypatch):
    pool = FakePool()
    monkeypatch.setattr(db, '_pool', pool)
    return pool


@pytest.fixture
async def client(fake_pool):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url='http://testserver') as http_client:
        yield http_client
