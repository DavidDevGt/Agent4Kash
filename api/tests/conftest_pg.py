"""
Fixtures for PostgreSQL integration tests.
"""

import os
import pytest
import pytest_asyncio
from uuid import uuid4

# PostgreSQL test database URL
POSTGRES_TEST_URL = os.environ.get(
    "DATABASE_URL", "postgresql+asyncpg://test:test@localhost:5432/ie_agent_test"
)


@pytest_asyncio.fixture(scope="session")
async def pg_engine():
    """Create PostgreSQL test engine."""
    from sqlalchemy.ext.asyncio import create_async_engine

    engine = create_async_engine(
        POSTGRES_TEST_URL,
        echo=False,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
    )

    yield engine

    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def pg_session(pg_engine):
    """Provides PostgreSQL database session."""
    from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

    session_maker = async_sessionmaker(
        pg_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with session_maker() as session:
        yield session


@pytest_asyncio.fixture(scope="session")
async def setup_pg_schema(pg_engine):
    """Create PostgreSQL schema for testing."""
    from app.database import Base
    from app.models.transaction import Transaction
    from app.models.account import Account
    from app.models.category import Category
    from app.models.budget import Budget

    async with pg_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield

    async with pg_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
def pg_sample_account(pg_session) -> Account:
    """Creates a sample account in PostgreSQL."""
    from app.models.account import Account

    account = Account(
        id=str(uuid4()),
        nombre=f"Cuenta Test {uuid4().hex[:8]}",
        tipo="efectivo",
        saldo_inicial=5000.00,
        saldo_actual=5000.00,
        moneda="MXN",
    )
    pg_session.add(account)
    pg_session.commit()
    return account


@pytest.fixture
def pg_sample_category(pg_session) -> Category:
    """Creates a sample category in PostgreSQL."""
    from app.models.category import Category

    category = Category(
        id=str(uuid4()),
        nombre=f"Categoria Test {uuid4().hex[:8]}",
        tipo="gasto",
    )
    pg_session.add(category)
    pg_session.commit()
    return category


@pytest.fixture
def pg_sample_transaction(pg_session, pg_sample_account, pg_sample_category):
    """Creates a sample transaction in PostgreSQL."""
    from app.models.transaction import Transaction
    from datetime import datetime

    transaction = Transaction(
        id=str(uuid4()),
        descripcion="Transacción de prueba PostgreSQL",
        monto=150.50,
        fecha=datetime.utcnow(),
        cuenta_id=pg_sample_account.id,
        categoria_id=pg_sample_category.id,
        es_ingreso="gasto",
    )
    pg_session.add(transaction)
    pg_session.commit()
    return transaction


@pytest.fixture
def pg_sample_budget(pg_session, pg_sample_category):
    """Creates a sample budget in PostgreSQL."""
    from app.models.budget import Budget
    from datetime import datetime

    budget = Budget(
        id=str(uuid4()),
        categoria_id=pg_sample_category.id,
        limite=2000.00,
        gastado=500.00,
        mes=datetime.utcnow().month,
        ano=datetime.utcnow().year,
        alerta_porcentaje=80,
    )
    pg_session.add(budget)
    pg_session.commit()
    return budget
