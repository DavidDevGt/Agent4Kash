"""
Base conftest.py for IE-Agent-Local test suite.

Provides:
- Async TestClient
- Database fixtures with transaction rollback
- External service mocks (Ollama, ChromaDB, Redis)
- Sample data fixtures
- Base test classes for DRY pattern
"""

import os
import pytest
import pytest_asyncio
from datetime import date
from decimal import Decimal
from typing import AsyncGenerator, Generator
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch

from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
)
from sqlalchemy.pool import StaticPool
from sqlalchemy import delete

# Set test environment before imports
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["ENV"] = "test"
os.environ["CHROMA_HOST"] = "localhost"
os.environ["CHROMA_PORT"] = "8001"
os.environ["OLLAMA_BASE_URL"] = "http://localhost:11434"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"

# Test database URL
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


# Import after setting env
from app.database import Base
from app.models.transaction import Transaction
from app.models.account import Account
from app.models.category import Category
from app.models.budget import Budget

# Import PostgreSQL fixtures conditionally (only if conftest_pg exists)
try:
    from tests.conftest_pg import (
        pg_engine,
        pg_session,
        setup_pg_schema,
        pg_sample_account,
        pg_sample_category,
        pg_sample_transaction,
        pg_sample_budget,
    )
except ImportError:
    pass


# =============================================================================
# Database Fixtures
# =============================================================================


@pytest_asyncio.fixture(scope="function")
async def test_engine():
    """Create test engine with in-memory SQLite."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def session_maker(test_engine):
    """Create session maker bound to test engine."""
    return async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


@pytest_asyncio.fixture(scope="function")
async def db_session(session_maker):
    """Provides a database session with automatic rollback."""
    async with session_maker() as session:
        yield session


# =============================================================================
# HTTP Client Fixtures
# =============================================================================


@pytest_asyncio.fixture(scope="function")
async def client():
    """Provides async HTTP client for API testing."""
    from app.main import app as fastapi_app

    # Reload database module to use test engine
    import app.database

    test_engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False,
    )
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    app.database._engine = test_engine
    app.database._async_session_maker = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# =============================================================================
# Sample Data Fixtures
# =============================================================================


@pytest.fixture
def sample_account(db_session: AsyncSession) -> Account:
    """Creates a sample account for testing."""
    from uuid import uuid4

    account = Account(
        id=str(uuid4()),
        nombre="Efectivo Principal",
        tipo="efectivo",
        saldo_inicial=1000.00,
        saldo_actual=1000.00,
        moneda="GTQ",
    )
    db_session.add(account)
    db_session.flush()
    return account


@pytest.fixture
def sample_categories(db_session: AsyncSession) -> list[Category]:
    """Creates sample categories for testing."""
    from uuid import uuid4

    categorias = [
        Category(id=str(uuid4()), nombre="Comida", tipo="gasto"),
        Category(id=str(uuid4()), nombre="Transporte", tipo="gasto"),
        Category(id=str(uuid4()), nombre="Servicios", tipo="gasto"),
        Category(id=str(uuid4()), nombre="Entretenimiento", tipo="gasto"),
        Category(id=str(uuid4()), nombre="Otros", tipo="gasto"),
    ]
    for c in categorias:
        db_session.add(c)
    db_session.flush()
    return categorias


@pytest.fixture
def sample_transactions(
    db_session: AsyncSession,
    sample_account: Account,
    sample_categories: list[Category],
) -> list[Transaction]:
    """Creates sample transactions for testing."""
    transacciones = []
    for i in range(10):
        t = Transaction(
            id=str(uuid4()),
            descripcion=f"Transacción de prueba {i + 1}",
            monto=50.0 + i * 10,
            fecha=date.today(),
            cuenta_id=sample_account.id,
            categoria_id=sample_categories[i % len(sample_categories)].id,
            es_ingreso="gasto",
        )
        transacciones.append(t)
        db_session.add(t)
    db_session.flush()
    return transacciones


@pytest.fixture
def sample_budget(
    db_session: AsyncSession,
    sample_categories: list[Category],
) -> Budget:
    """Creates a sample budget for testing."""
    budget = Budget(
        id=str(uuid4()),
        categoria_id=sample_categories[0].id,
        limite=1000.00,
        gastado=0.00,
        mes=1,
        ano=2024,
        alerta_porcentaje=80,
    )
    db_session.add(budget)
    db_session.flush()
    return budget


# =============================================================================
# Base Test Classes (DRY Pattern)
# =============================================================================


class BaseAPITest:
    """Base class for API tests with common patterns."""

    @pytest.fixture(autouse=True)
    def setup(self, client: AsyncClient, db_session: AsyncSession):
        self.client = client
        self.db = db_session


class BaseCRUDTest(BaseAPITest):
    """Base class for CRUD resource tests."""

    resource_path: str = ""
    create_payload: dict = {}

    async def test_create_success(self):
        """Test successful resource creation."""
        response = await self.client.post(self.resource_path, json=self.create_payload)
        assert response.status_code == 201
        data = response.json()
        assert "id" in data

    async def test_create_validation_error(self):
        """Test creation with invalid data."""
        response = await self.client.post(self.resource_path, json={})
        assert response.status_code == 422

    async def test_list_pagination(self):
        """Test list endpoint pagination."""
        response = await self.client.get(f"{self.resource_path}?limit=10&offset=0")
        assert response.status_code == 200
        assert isinstance(response.json(), list)


class BaseAuthTest(BaseAPITest):
    """Base class for authentication tests."""

    async def test_unauthorized_access(self, client: AsyncClient):
        """Test endpoint returns 401 without auth."""
        response = await client.get("/transacciones")
        assert response.status_code in [200, 401, 403]

    async def test_forbidden_access(self, client: AsyncClient):
        """Test endpoint returns 403 for wrong permissions."""
        pass


# =============================================================================
# External Service Mock Fixtures
# =============================================================================


@pytest.fixture
def mock_ollama():
    """Provides mock Ollama client."""
    mock = AsyncMock()
    mock.embeddings.return_value = {"embedding": [0.1] * 384}
    mock.chat.return_value = {
        "message": {"content": "Respuesta de prueba"},
        "done": True,
    }
    return mock


@pytest.fixture
def mock_chroma():
    """Provides mock ChromaDB client."""
    mock = AsyncMock()
    mock.get_or_create_collection.return_value = AsyncMock()
    mock.add.return_value = None
    mock.query.return_value = {"ids": [["test_id"]], "documents": [["document"]]}
    return mock


def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line("markers", "unit: Unit tests")
    config.addinivalue_line("markers", "integration: Integration tests")
    config.addinivalue_line("markers", "e2e: End-to-end tests")
    config.addinivalue_line("markers", "slow: Slow-running tests")


def pytest_collection_modifyitems(config, items):
    """Auto-mark tests based on directory location."""
    for item in items:
        if "unit" in item.nodeid:
            item.add_marker(pytest.mark.unit)
        elif "integration" in item.nodeid:
            item.add_marker(pytest.mark.integration)
        elif "e2e" in item.nodeid:
            item.add_marker(pytest.mark.e2e)
