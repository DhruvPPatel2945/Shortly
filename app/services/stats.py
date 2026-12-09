'''Click analytics: the three queries the Express controller ran, unchanged.'''

from datetime import UTC, datetime

from .. import db

STATS_QUERY = '''
SELECT
  u.id,
  u.short_code,
  u.long_url,
  u.created_at,
  COUNT(c.id)::int AS total_clicks
FROM urls u
LEFT JOIN clicks c ON c.url_id = u.id
WHERE u.short_code = $1
GROUP BY u.id;
'''

DAILY_QUERY = '''
SELECT
  DATE(clicked_at)::text AS date,
  COUNT(*)::int AS clicks
FROM clicks
WHERE url_id = $1
GROUP BY DATE(clicked_at)
ORDER BY DATE(clicked_at) DESC;
'''

REFERRER_QUERY = '''
SELECT
  COALESCE(NULLIF(referrer, ''), 'direct') AS referrer,
  COUNT(*)::int AS clicks
FROM clicks
WHERE url_id = $1
GROUP BY COALESCE(NULLIF(referrer, ''), 'direct')
ORDER BY clicks DESC
LIMIT 10;
'''


def _to_js_iso(moment: datetime) -> str:
    '''Format a timestamp the way JSON.stringify(Date) does: 2026-01-01T00:00:00.000Z.'''
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    moment = moment.astimezone(UTC)
    return moment.strftime('%Y-%m-%dT%H:%M:%S.') + f'{moment.microsecond // 1000:03d}Z'


async def get_stats(short_code: str) -> dict | None:
    rows = await db.fetch(STATS_QUERY, short_code)
    if not rows:
        return None

    url = rows[0]
    daily = await db.fetch(DAILY_QUERY, url['id'])
    referrers = await db.fetch(REFERRER_QUERY, url['id'])

    return {
        'shortCode': url['short_code'],
        'longUrl': url['long_url'],
        'createdAt': _to_js_iso(url['created_at']),
        'totalClicks': url['total_clicks'],
        'clicksPerDay': [{'date': row['date'], 'clicks': row['clicks']} for row in daily],
        'topReferrers': [{'referrer': row['referrer'], 'clicks': row['clicks']} for row in referrers],
    }
