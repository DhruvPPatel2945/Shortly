'''FastAPI application object, the counterpart of src/app.js.'''

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .config import get_settings
from .db import close_pool
from .routers import api, redirect

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)-8s %(name)s | %(message)s',
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await close_pool()


app = FastAPI(
    title='Shortly API',
    version='1.0.0',
    summary='URL shortener with click analytics',
    lifespan=lifespan,
)

# API routes first, short-link redirect last: the same order the Express app
# registered them in.
app.include_router(api.router)
app.include_router(redirect.router)


if __name__ == '__main__':
    # `python -m app.main` starts the server with the PORT from .env.
    import uvicorn

    settings = get_settings()
    uvicorn.run('app.main:app', host='0.0.0.0', port=settings.port, reload=False)
