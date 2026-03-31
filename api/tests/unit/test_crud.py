"""Unit tests for CRUD operations on /transacciones."""

import pytest
from decimal import Decimal


@pytest.mark.unit
class TestTransactionCreate:
    """Tests for POST /transacciones."""

    async def test_create_minimal(self, client, sample_account):
        """Test creating transaction with minimal data."""
        response = await client.post(
            "/transacciones",
            json={
                "descripcion": "Café",
                "monto": "45.00",
                "account_id": str(sample_account.id),
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["descripcion"] == "Café"

    async def test_create_full(self, client, sample_account, sample_categories):
        """Test creating transaction with all fields."""
        response = await client.post(
            "/transacciones",
            json={
                "descripcion": "Uber a la oficina",
                "monto": "85.50",
                "account_id": str(sample_account.id),
                "category_id": str(sample_categories[1].id),
                "tipo": "gasto",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["monto"] == "85.50"

    async def test_create_invalid_monto_negativo(self, client, sample_account):
        """Test creating transaction with negative amount."""
        response = await client.post(
            "/transacciones",
            json={
                "descripcion": "Test",
                "monto": "-50.00",
                "account_id": str(sample_account.id),
            },
        )
        assert response.status_code in [422, 400]

    async def test_create_invalid_monto_cero(self, client, sample_account):
        """Test creating transaction with zero amount."""
        response = await client.post(
            "/transacciones",
            json={
                "descripcion": "Test",
                "monto": "0",
                "account_id": str(sample_account.id),
            },
        )
        assert response.status_code in [422, 400]

    async def test_create_empty_descripcion(self, client, sample_account):
        """Test creating transaction with empty description."""
        response = await client.post(
            "/transacciones",
            json={
                "descripcion": "",
                "monto": "50.00",
                "account_id": str(sample_account.id),
            },
        )
        assert response.status_code == 422

    async def test_create_nonexistent_account(self, client):
        """Test creating transaction with non-existent account."""
        response = await client.post(
            "/transacciones",
            json={
                "descripcion": "Test",
                "monto": "50.00",
                "account_id": "00000000-0000-0000-0000-000000000000",
            },
        )
        assert response.status_code in [404, 422]


@pytest.mark.unit
class TestTransactionRead:
    """Tests for GET /transacciones/{id}."""

    async def test_get_by_id(self, client, sample_transactions):
        """Test getting transaction by ID."""
        tx = sample_transactions[0]
        response = await client.get(f"/transacciones/{tx.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == tx.id

    async def test_get_not_found(self, client):
        """Test getting non-existent transaction."""
        response = await client.get(
            "/transacciones/00000000-0000-0000-0000-000000000000"
        )
        assert response.status_code == 404


@pytest.mark.unit
class TestTransactionList:
    """Tests for GET /transacciones."""

    async def test_list_default(self, client, sample_transactions):
        """Test listing transactions with defaults."""
        response = await client.get("/transacciones")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

    async def test_list_pagination(self, client, sample_transactions):
        """Test pagination parameters."""
        response = await client.get("/transacciones?limit=5&offset=0")
        assert response.status_code == 200
        assert len(response.json()) <= 5


@pytest.mark.unit
class TestTransactionUpdate:
    """Tests for PATCH /transacciones/{id}."""

    async def test_update_monto(self, client, sample_transactions):
        """Test updating transaction amount."""
        tx = sample_transactions[0]
        response = await client.patch(
            f"/transacciones/{tx.id}",
            json={"monto": "100.00"},
        )
        assert response.status_code == 200

    async def test_update_not_found(self, client):
        """Test updating non-existent transaction."""
        response = await client.patch(
            "/transacciones/00000000-0000-0000-0000-000000000000",
            json={"monto": "100.00"},
        )
        assert response.status_code == 404


@pytest.mark.unit
class TestTransactionDelete:
    """Tests for DELETE /transacciones/{id}."""

    async def test_delete(self, client, sample_transactions):
        """Test deleting transaction."""
        tx = sample_transactions[0]
        response = await client.delete(f"/transacciones/{tx.id}")
        assert response.status_code == 204

        response = await client.get(f"/transacciones/{tx.id}")
        assert response.status_code == 404

    async def test_delete_not_found(self, client):
        """Test deleting non-existent transaction."""
        response = await client.delete(
            "/transacciones/00000000-0000-0000-0000-000000000000"
        )
        assert response.status_code == 404
