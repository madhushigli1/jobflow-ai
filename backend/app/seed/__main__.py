import asyncio

import structlog

from app.db import SessionLocal, engine
from app.observability import configure_logging
from app.seed.loader import load_catalog


async def main() -> None:
    configure_logging()
    async with SessionLocal() as session:
        count = await load_catalog(session)
    await engine.dispose()
    structlog.get_logger().info("seed.catalog_loaded", jobs=count)


if __name__ == "__main__":
    asyncio.run(main())
