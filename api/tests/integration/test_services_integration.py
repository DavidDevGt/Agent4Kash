"""Integration tests for worker tasks with real external services."""

import pytest
import asyncio
from uuid import uuid4


@pytest.mark.integration
class TestWorkerWithRealServices:
    """Integration tests for worker tasks using real ChromaDB and Ollama."""

    @pytest.fixture(autouse=True)
    def setup_services(self):
        """Ensure services are available."""
        import os

        os.environ["CHROMA_HOST"] = "localhost"
        os.environ["CHROMA_PORT"] = "8001"
        os.environ["OLLAMA_BASE_URL"] = "http://localhost:11434"

    async def test_embedding_generation(self):
        """Test embedding generation with real Ollama."""
        from app.ollama import OllamaClient

        client = OllamaClient()
        try:
            embedding = await client.embed("Test transaction description")
            assert isinstance(embedding, list)
            assert len(embedding) > 0
        finally:
            await client.close()

    async def test_chroma_collection_operations(self):
        """Test ChromaDB collection operations."""
        from app.chroma import get_or_create_collection

        collection = get_or_create_collection()

        test_id = str(uuid4())
        collection.add(
            ids=[test_id],
            documents=["Test document"],
            metadatas=[{"test": "metadata"}],
        )

        results = collection.get(ids=[test_id])
        assert results["ids"][0] == test_id

        collection.delete(ids=[test_id])

    async def test_worker_task_embedding(self):
        """Test embedding worker task with real services."""
        from app.worker import generar_embedding
        from tests.conftest_pg import pg_session

        async with pg_session() as session:
            from app.models.transaction import Transaction
            from datetime import datetime

            tx = Transaction(
                id=str(uuid4()),
                descripcion="Café en Starbucks",
                monto=45.50,
                fecha=datetime.utcnow(),
                cuenta_id=str(uuid4()),
                es_ingreso="gasto",
            )
            session.add(tx)
            await session.commit()

            result = await generar_embedding(ctx={}, transaction_id=tx.id)
            assert "error" not in result or result.get("error") is None


@pytest.mark.integration
class TestFullWorkflowIntegration:
    """End-to-end integration tests for complete workflows."""

    async def test_transaction_to_embedding_workflow(self):
        """Test complete workflow: create transaction -> generate embedding."""
        from tests.conftest_pg import pg_session
        from app.worker import generar_embedding, clasificar_categoria

        async with pg_session() as session:
            from app.models.transaction import Transaction
            from app.models.account import Account
            from app.models.category import Category
            from datetime import datetime

            account = Account(
                id=str(uuid4()),
                nombre=f"Test Account {uuid4().hex[:6]}",
                tipo="efectivo",
                saldo_inicial=1000.0,
                saldo_actual=1000.0,
                moneda="MXN",
            )
            session.add(account)

            category = Category(
                id=str(uuid4()),
                nombre="Comida",
                tipo="gasto",
            )
            session.add(category)
            await session.commit()

            tx = Transaction(
                id=str(uuid4()),
                descripcion="Compra en supermercado",
                monto=250.00,
                fecha=datetime.utcnow(),
                cuenta_id=account.id,
                categoria_id=category.id,
                es_ingreso="gasto",
            )
            session.add(tx)
            await session.commit()

            result = await generar_embedding(ctx={}, transaction_id=tx.id)
            assert result.get("dimension", 0) > 0

            result = await clasificar_categoria(ctx={}, transaction_id=tx.id)
            assert result.get("categoria") is not None

    async def test_budget_verification_workflow(self):
        """Test budget verification with transactions."""
        from tests.conftest_pg import pg_session
        from app.worker import verificar_presupuesto
        from app.models.transaction import Transaction
        from app.models.account import Account
        from app.models.category import Category
        from app.models.budget import Budget
        from datetime import datetime

        async with pg_session() as session:
            account = Account(
                id=str(uuid4()),
                nombre=f"Test Account {uuid4().hex[:6]}",
                tipo="efectivo",
                saldo_inicial=5000.0,
                saldo_actual=5000.0,
                moneda="MXN",
            )
            session.add(account)

            category = Category(
                id=str(uuid4()),
                nombre="Transporte",
                tipo="gasto",
            )
            session.add(category)
            await session.commit()

            budget = Budget(
                id=str(uuid4()),
                categoria_id=category.id,
                limite=1000.0,
                gastado=0.0,
                mes=datetime.utcnow().month,
                ano=datetime.utcnow().year,
                alerta_porcentaje=80,
            )
            session.add(budget)

            tx = Transaction(
                id=str(uuid4()),
                descripcion="Uber ride",
                monto=150.00,
                fecha=datetime.utcnow(),
                cuenta_id=account.id,
                categoria_id=category.id,
                es_ingreso="gasto",
            )
            session.add(tx)
            await session.commit()

            result = await verificar_presupuesto(ctx={}, transaction_id=tx.id)
            assert "gastado" in result
            assert result["gastado"] >= 150.0


@pytest.mark.e2e
class TestE2EChatWorkflow:
    """End-to-end tests for chat workflow with real services."""

    async def test_chat_with_real_services(self):
        """Test chat endpoint with real Ollama."""
        from httpx import AsyncClient, ASGITransport
        from app.main import app

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/chat",
                json={
                    "mensaje": "Hola, ¿cómo estás?",
                    "incluir_contexto_financiero": False,
                },
            )
            assert response.status_code in [200, 503]

    async def test_chat_with_context(self):
        """Test chat with financial context."""
        from tests.conftest_pg import pg_session
        from httpx import AsyncClient, ASGITransport
        from app.main import app
        from app.models.transaction import Transaction
        from app.models.account import Account
        from app.models.category import Category
        from datetime import datetime
        from uuid import uuid4

        async with pg_session() as session:
            account = Account(
                id=str(uuid4()),
                nombre=f"Test Account {uuid4().hex[:6]}",
                tipo="efectivo",
                saldo_inicial=10000.0,
                saldo_actual=10000.0,
                moneda="MXN",
            )
            session.add(account)

            category = Category(
                id=str(uuid4()),
                nombre="Servicios",
                tipo="gasto",
            )
            session.add(category)
            await session.commit()

            for i in range(5):
                tx = Transaction(
                    id=str(uuid4()),
                    descripcion=f"Pago de servicio {i + 1}",
                    monto=100.0 + i * 20,
                    fecha=datetime.utcnow(),
                    cuenta_id=account.id,
                    categoria_id=category.id,
                    es_ingreso="gasto",
                )
                session.add(tx)
            await session.commit()

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/chat",
                json={
                    "mensaje": "¿Cuánto gasté en servicios este mes?",
                    "incluir_contexto_financiero": True,
                },
            )
            assert response.status_code in [200, 503]
            if response.status_code == 200:
                data = response.json()
                assert "respuesta" in data
                assert "tiempo_ms" in data
