from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from collections.abc import AsyncGenerator


DATABASE_URL = "postgresql+asyncpg://investigator:investigator@localhost:5433/incidents"
engine = create_async_engine(DATABASE_URL)


async_session = async_sessionmaker(engine, expire_on_commit=False)

class Base(DeclarativeBase):
    pass



async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session