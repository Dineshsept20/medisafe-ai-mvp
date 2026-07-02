"""
Database configuration for MediSafe AI MVP.

Uses SQLAlchemy with async SQLite for database operations.
"""

import logging
from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float
from datetime import datetime

from app.config import settings

logger = logging.getLogger(__name__)


# Ensure data directory exists
data_dir = Path("./data")
data_dir.mkdir(exist_ok=True)

# Ensure the database URL uses aiosqlite driver
database_url = settings.database_url
if database_url.startswith("sqlite:///"):
    # Convert sqlite:/// to sqlite+aiosqlite:///
    database_url = database_url.replace("sqlite:///", "sqlite+aiosqlite:///")

# Create async engine
engine = create_async_engine(
    database_url,
    echo=settings.debug,  # Log SQL queries in debug mode
)

# Create async session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Base class for all database models."""
    pass


class InteractionCheck(Base):
    """Model to store drug interaction check history."""
    
    __tablename__ = "interaction_checks"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Drug information
    drug1_input = Column(String(255), nullable=False)
    drug1_normalized = Column(String(255), nullable=True)
    drug2_input = Column(String(255), nullable=False)
    drug2_normalized = Column(String(255), nullable=True)
    
    # Interaction results
    interaction_found = Column(Boolean, default=False)
    severity = Column(String(50), nullable=True)  # major, moderate, minor, none
    fda_description = Column(Text, nullable=True)
    ai_explanation = Column(Text, nullable=True)
    
    # Metadata
    processing_time_ms = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<InteractionCheck {self.drug1_input} + {self.drug2_input}>"


async def create_tables():
    """Create all database tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_tables():
    """Drop all database tables (use with caution)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def get_db() -> AsyncSession:
    """
    Dependency to get database session.
    
    Usage in FastAPI:
        @app.get("/items")
        async def get_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            logger.error(f"Database session error, rolling back: {e}")
            await session.rollback()
            raise
        finally:
            await session.close()
