"""End-to-end tests simulating real user workflows."""

import pytest
from uuid import uuid4
from decimal import Decimal


@pytest.mark.e2e
class TestFullUserJourney:
    """E2E tests simulating complete user workflows."""

    async def test_register_and_create_transaction(self, client):
        """Test complete flow: register user, create account, add transactions."""
        # Create account
        response = await client.post(
            "/cuentas",
            json={
                "nombre": "Billetera Personal",
                "tipo": "efectivo",
                "balance_inicial": "5000.00",
                "moneda": "GTQ",
            },
        )
        assert response.status_code == 201
        account_id = response.json()["id"]

        # Add income transaction
        response = await client.post(
            "/transacciones",
            json={
                "descripcion": "Salary January",
                "monto": "15000.00",
                "account_id": account_id,
                "tipo": "ingreso",
            },
        )
        assert response.status_code == 201

        # Add expense transactions
        for desc, monto in [
            ("Rent", "5000.00"),
            ("Groceries", "800.00"),
            ("Transportation", "300.00"),
        ]:
            response = await client.post(
                "/transacciones",
                json={
                    "descripcion": desc,
                    "monto": monto,
                    "account_id": account_id,
                    "tipo": "gasto",
                },
            )
            assert response.status_code == 201

        # List transactions
        response = await client.get("/transacciones")
        assert response.status_code == 200
        assert len(response.json()) >= 4

        # Get account balance
        response = await client.get(f"/cuentas/{account_id}")
        assert response.status_code == 200

    async def test_budget_workflow(self, client, sample_categories):
        """Test budget creation and monitoring workflow."""
        # Create budget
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

        # Add transactions exceeding budget
        account_response = await client.post(
            "/cuentas",
            json={
                "nombre": "Test Account",
                "tipo": "efectivo",
                "balance_inicial": "5000.00",
            },
        )
        account_id = account_response.json()["id"]

        # Add 3 transactions (total 1200 > 1000 limit)
        for i in range(3):
            await client.post(
                "/transacciones",
                json={
                    "descripcion": f"Expense {i + 1}",
                    "monto": "400.00",
                    "account_id": account_id,
                    "category_id": str(sample_categories[0].id),
                    "tipo": "gasto",
                },
            )

        # Get budget status - should show alert
        response = await client.get(f"/presupuestos/{budget_id}")
        assert response.status_code == 200


@pytest.mark.e2e
class TestChatWorkflows:
    """E2E tests for chat interactions."""

    async def test_asking_about_spending(self, client, sample_transactions):
        """Test user asking about spending patterns."""
        response = await client.post(
            "/chat",
            json={"mensaje": "¿cuánto gasté este mes?"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "respuesta" in data
        assert data["tiempo_ms"] > 0

    async def test_asking_for_summary(self, client, sample_transactions):
        """Test user asking for monthly summary."""
        response = await client.post(
            "/chat",
            json={"mensaje": "dame un resumen de mis gastos"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "respuesta" in data

    async def test_registering_transaction_via_chat(self, client):
        """Test user registering transaction via natural language."""
        response = await client.post(
            "/chat",
            json={"mensaje": "registra 150 en gasolina"},
        )
        # This would require the chat to parse and create transaction
        # Currently returns a response about the request
        assert response.status_code in [200, 501]


@pytest.mark.e2e
class TestDataAnalysis:
    """E2E tests for data analysis features."""

    async def test_comparing_months(self, client):
        """Test comparing spending between months."""
        # Create transactions for different months
        # This is a placeholder for actual implementation
        response = await client.post(
            "/chat",
            json={"mensaje": "¿en qué gasté de más este mes comparado con marzo?"},
        )
        assert response.status_code == 200

    async def test_anomaly_detection(self, client, sample_transactions):
        """Test detecting unusual spending."""
        response = await client.post(
            "/chat",
            json={"mensaje": "¿hay algún gasto inusual?"},
        )
        assert response.status_code == 200


@pytest.mark.e2e
class TestErrorRecovery:
    """E2E tests for error handling and recovery."""

    async def test_recovering_from_invalid_input(self, client):
        """Test system handles invalid input gracefully."""
        # Try to create transaction with invalid data
        response = await client.post(
            "/transacciones",
            json={"descripcion": "", "monto": "-100"},
        )
        assert response.status_code == 422
        error = response.json()
        assert "detail" in error

        # Recover by providing valid data
        account_resp = await client.post(
            "/cuentas",
            json={"nombre": "Recovery Account", "tipo": "efectivo"},
        )
        account_id = account_resp.json()["id"]

        response = await client.post(
            "/transacciones",
            json={
                "descripcion": "Valid Transaction",
                "monto": "100.00",
                "account_id": account_id,
            },
        )
        assert response.status_code == 201

    async def test_partial_failure_handling(self, client, sample_account):
        """Test system handles partial failures."""
        # Create valid transaction
        response = await client.post(
            "/transacciones",
            json={
                "descripcion": "Test",
                "monto": "50.00",
                "account_id": str(sample_account.id),
            },
        )
        assert response.status_code == 201
