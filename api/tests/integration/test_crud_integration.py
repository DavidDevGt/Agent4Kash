"""Integration tests for CRUD operations with external services."""

import pytest
from unittest.mock import AsyncMock, patch
from uuid import uuid4
from decimal import Decimal
from datetime import date


@pytest.mark.integration
class TestTransactionCRUDIntegration:
    """Integration tests for full transaction CRUD flow."""

    async def test_full_transaction_lifecycle(
        self,
        client,
        sample_account,
        sample_categories,
    ):
        """Test complete CRUD: create, read, update, delete."""
        create_payload = {
            "descripcion": "Integration Test Transaction",
            "monto": "150.00",
            "account_id": str(sample_account.id),
            "tipo": "gasto",
        }

        # CREATE
        response = await client.post("/transacciones", json=create_payload)
        assert response.status_code == 201
        tx_id = response.json()["id"]

        # READ
        response = await client.get(f"/transacciones/{tx_id}")
        assert response.status_code == 200
        assert response.json()["descripcion"] == "Integration Test Transaction"

        # UPDATE
        response = await client.patch(
            f"/transacciones/{tx_id}",
            json={"descripcion": "Updated Transaction"},
        )
        assert response.status_code == 200
        assert response.json()["descripcion"] == "Updated Transaction"

        # DELETE
        response = await client.delete(f"/transacciones/{tx_id}")
        assert response.status_code == 204

        # VERIFY DELETED
        response = await client.get(f"/transacciones/{tx_id}")
        assert response.status_code == 404

    async def test_transaction_with_category(
        self,
        client,
        sample_account,
        sample_categories,
    ):
        """Test creating transaction with category."""
        response = await client.post(
            "/transacciones",
            json={
                "descripcion": "Coffee",
                "monto": "25.00",
                "account_id": str(sample_account.id),
                "category_id": str(sample_categories[0].id),
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["category_id"] == str(sample_categories[0].id)


@pytest.mark.integration
class TestAccountIntegration:
    """Integration tests for account operations."""

    async def test_account_lifecycle(self, client):
        """Test account creation and retrieval."""
        response = await client.post(
            "/cuentas",
            json={
                "nombre": "Test Account",
                "tipo": "efectivo",
                "balance_inicial": "500.00",
                "moneda": "GTQ",
            },
        )
        assert response.status_code == 201
        account_id = response.json()["id"]

        response = await client.get(f"/cuentas/{account_id}")
        assert response.status_code == 200

        response = await client.get("/cuentas")
        assert response.status_code == 200
        assert len(response.json()) > 0

    async def test_account_update_balance(self, client, sample_account):
        """Test updating account balance."""
        response = await client.patch(
            f"/cuentas/{sample_account.id}",
            json={"balance_actual": "2000.00"},
        )
        assert response.status_code == 200


@pytest.mark.integration
class TestBudgetIntegration:
    """Integration tests for budget operations."""

    async def test_budget_lifecycle(
        self,
        client,
        sample_categories,
    ):
        """Test budget creation and retrieval."""
        response = await client.post(
            "/presupuestos",
            json={
                "category_id": str(sample_categories[0].id),
                "limite": "1000.00",
                "periodo": "mensual",
                "anio": 2024,
                "mes": 1,
            },
        )
        assert response.status_code == 201
        budget_id = response.json()["id"]

        response = await client.get(f"/presupuestos/{budget_id}")
        assert response.status_code == 200

    async def test_list_budgets(self, client, sample_budget):
        """Test listing budgets."""
        response = await client.get("/presupuestos")
        assert response.status_code == 200


@pytest.mark.integration
class TestChatIntegration:
    """Integration tests for chat endpoint."""

    async def test_chat_with_mocked_services(
        self,
        client,
        mock_ollama,
        mock_chroma,
    ):
        """Test chat with mocked Ollama and ChromaDB."""
        with patch("app.routers.chat.ollama_client", mock_ollama):
            response = await client.post(
                "/chat",
                json={"mensaje": "¿cuánto gasté este mes?"},
            )
            assert response.status_code == 200
            data = response.json()
            assert "respuesta" in data
            assert "tiempo_ms" in data

    async def test_chat_without_context(
        self,
        client,
        mock_ollama,
    ):
        """Test chat without financial context."""
        with patch("app.routers.chat.ollama_client", mock_ollama):
            response = await client.post(
                "/chat",
                json={
                    "mensaje": "hola",
                    "incluir_contexto_financiero": False,
                },
            )
            assert response.status_code == 200


@pytest.mark.integration
class TestServiceHealthIntegration:
    """Integration tests for service health checks."""

    async def test_health_with_service_status(self, client):
        """Test health endpoint returns service status."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
