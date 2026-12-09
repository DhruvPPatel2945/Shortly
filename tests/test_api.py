import pytest

from app.config import get_settings
from app.services import urls as url_service

INVALID_URL_ERROR = {'error': 'longUrl must be a valid HTTP or HTTPS URL'}
NOT_FOUND_ERROR = {'error': 'Short URL not found'}


async def _create(client, long_url='https://example.com/landing'):
    response = await client.post('/api/shorten', json={'longUrl': long_url})
    return response.json()['shortCode']


async def test_shorten_returns_code_and_url(client):
    response = await client.post('/api/shorten', json={'longUrl': 'https://example.com/docs?a=1'})

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {'shortCode', 'shortUrl'}
    assert len(body['shortCode']) == 7
    assert body['shortUrl'] == get_settings().base_url.rstrip('/') + '/' + body['shortCode']


@pytest.mark.parametrize('payload', [
    {'longUrl': 'ftp://example.com/file'},
    {'longUrl': 'javascript:alert(1)'},
    {'longUrl': ''},
    {'longUrl': 42},
    {},
])
async def test_shorten_rejects_invalid_input(client, payload):
    response = await client.post('/api/shorten', json=payload)

    assert response.status_code == 400
    assert response.json() == INVALID_URL_ERROR


async def test_shorten_retries_when_a_code_collides(client, fake_pool, monkeypatch):
    fake_pool.add_url('TAKEN01', 'https://existing.example')
    codes = iter(['TAKEN01', 'FREE002'])
    monkeypatch.setattr(url_service, 'generate_short_code', lambda: next(codes))

    response = await client.post('/api/shorten', json={'longUrl': 'https://example.com/new'})

    assert response.status_code == 201
    assert response.json()['shortCode'] == 'FREE002'


async def test_redirect_returns_302_and_logs_click(client, fake_pool):
    short_code = await _create(client, 'https://example.com/landing')

    response = await client.get('/' + short_code, headers={'referer': 'https://news.example.com'})

    assert response.status_code == 302
    assert response.headers['location'] == 'https://example.com/landing'
    assert fake_pool.clicks[-1]['referrer'] == 'https://news.example.com'


async def test_redirect_without_referer_stores_null(client, fake_pool):
    short_code = await _create(client)

    response = await client.get('/' + short_code)

    assert response.status_code == 302
    assert fake_pool.clicks[-1]['referrer'] is None


async def test_redirect_unknown_code_returns_404(client):
    response = await client.get('/doesnotexist')

    assert response.status_code == 404
    assert response.json() == NOT_FOUND_ERROR


async def test_stats_returns_analytics_shape(client, fake_pool):
    short_code = await _create(client, 'https://example.com/x')
    await client.get('/' + short_code, headers={'referer': 'https://ref.example.com'})
    await client.get('/' + short_code)

    response = await client.get('/api/stats/' + short_code)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {'shortCode', 'longUrl', 'createdAt', 'totalClicks', 'clicksPerDay', 'topReferrers'}
    assert body['shortCode'] == short_code
    assert body['longUrl'] == 'https://example.com/x'
    assert body['createdAt'].endswith('Z')
    assert body['totalClicks'] == 2
    assert body['clicksPerDay'][0]['clicks'] == 2
    assert {row['referrer'] for row in body['topReferrers']} == {'direct', 'https://ref.example.com'}


async def test_stats_unknown_code_returns_404(client):
    response = await client.get('/api/stats/doesnotexist')

    assert response.status_code == 404
    assert response.json() == NOT_FOUND_ERROR
