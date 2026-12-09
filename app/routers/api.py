'''POST /api/shorten and GET /api/stats/{short_code}.'''

import logging

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from ..schemas import ErrorResponse, ShortenResponse, StatsResponse
from ..services import stats as stats_service
from ..services import urls as url_service
from ..utils.validate_url import validate_url

logger = logging.getLogger(__name__)

router = APIRouter(prefix='/api', tags=['api'])

INVALID_URL = {'error': 'longUrl must be a valid HTTP or HTTPS URL'}
NOT_FOUND = {'error': 'Short URL not found'}


@router.post(
    '/shorten',
    status_code=201,
    response_model=ShortenResponse,
    responses={400: {'model': ErrorResponse}, 500: {'model': ErrorResponse}},
)
async def shorten_url(request: Request):
    '''Create a short link for an absolute http(s) URL.'''
    try:
        body = await request.json()
    except Exception:  # empty body, wrong content type, malformed JSON
        body = None

    long_url = body.get('longUrl') if isinstance(body, dict) else None

    if not isinstance(long_url, str) or not validate_url(long_url):
        return JSONResponse(status_code=400, content=INVALID_URL)

    try:
        return await url_service.create_short_url(long_url)
    except Exception:
        logger.exception('Could not create short URL')
        return JSONResponse(status_code=500, content={'error': 'Could not create short URL'})


@router.get(
    '/stats/{short_code}',
    response_model=StatsResponse,
    responses={404: {'model': ErrorResponse}, 500: {'model': ErrorResponse}},
)
async def get_stats(short_code: str):
    '''Click analytics for one short code.'''
    try:
        stats = await stats_service.get_stats(short_code)
    except Exception:
        logger.exception('Could not fetch analytics for %s', short_code)
        return JSONResponse(status_code=500, content={'error': 'Could not fetch analytics'})

    if stats is None:
        return JSONResponse(status_code=404, content=NOT_FOUND)
    return stats
