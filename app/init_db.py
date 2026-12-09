'''Apply sql/schema.sql to the configured database.

Usage: python -m app.init_db
'''

import asyncio
from pathlib import Path

from .db import close_pool, init_pool

SCHEMA_PATH = Path(__file__).resolve().parent.parent / 'sql' / 'schema.sql'


async def main() -> None:
    sql = SCHEMA_PATH.read_text(encoding='utf-8')
    pool = await init_pool()
    async with pool.acquire() as connection:
        await connection.execute(sql)
    await close_pool()
    print('Applied ' + SCHEMA_PATH.name)


if __name__ == '__main__':
    asyncio.run(main())
