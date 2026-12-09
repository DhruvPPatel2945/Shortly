'''GET /{short_code}: resolve the code, log the click, redirect to the target.'''

import logging
from urllib.parse import quote

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, RedirectResponse

from ..schemas import ErrorResponse
from ..services import urls as url_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=['redirect'])

NOT_FOUND = {'error': 'Short URL not found'}

# Characters a Location header may carry unescaped; anything else is
# percent-encoded so a non-latin-1 destination cannot break the response.
_SAFE = ':/?#[]@!$&()*+,;=%~-._'


def _location(url: str) -> str:
    try:
        url.encode('latin-1')
    except UnicodeEncodeError:
        return quote(url, safe=_SAFE)
    return url


@router.get(
    '/{short_code}',
    responses={
        302: {'description': 'Redirect to the original URL'},
        404: {'model': ErrorResponse},
        500: {'model': ErrorResponse},
    },
)
async def redirect_to_long_url(short_code: str, request: Request):
    '''Send the visitor to long_url and record the click.'''
    try:
        row = await url_service.find_url(short_code)
        if row is None:
            return JSONResponse(status_code=404, content=NOT_FOUND)

        await url_service.record_click(row['id'], request.headers.get('referer'))
        return RedirectResponse(url=_location(row['long_url']), status_code=302)
    except Exception:
        logger.exception('Could not redirect %s', short_code)
        return JSONResponse(status_code=500, content={'error': 'Could not redirect'})
