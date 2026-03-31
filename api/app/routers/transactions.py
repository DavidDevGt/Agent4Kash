from datetime import datetime
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.transaction import Transaction
from app.models.account import Account
from app.models.category import Category
from app.schemas.transaction import (
    TransactionCreate,
    TransactionRead,
    TransactionUpdate,
)


router = APIRouter(prefix="/transacciones", tags=["transacciones"])


@router.post("", response_model=TransactionRead, status_code=201)
async def create_transaction(
    data: TransactionCreate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Account).where(Account.id == str(data.account_id)))
    cuenta = result.scalar_one_or_none()
    if not cuenta:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")

    if data.category_id:
        result = await db.execute(
            select(Category).where(Category.id == str(data.category_id))
        )
        categoria = result.scalar_one_or_none()
        if not categoria:
            raise HTTPException(status_code=404, detail="Categoría no encontrada")

    transaction = Transaction(
        id=str(data.account_id)[:36],
        descripcion=data.descripcion,
        monto=float(data.monto),
        cuenta_id=str(data.account_id),
        categoria_id=str(data.category_id) if data.category_id else None,
        es_ingreso=data.tipo,
        fecha=data.fecha or datetime.utcnow(),
        notas=data.notas,
    )
    db.add(transaction)
    await db.commit()
    await db.refresh(transaction)
    return transaction


@router.get("", response_model=list[TransactionRead])
async def list_transactions(
    cuenta_id: Optional[str] = None,
    categoria_id: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    query = select(Transaction).order_by(Transaction.fecha.desc())
    if cuenta_id:
        query = query.where(Transaction.cuenta_id == cuenta_id)
    if categoria_id:
        query = query.where(Transaction.categoria_id == categoria_id)
    query = query.limit(limit).offset(offset)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{transaction_id}", response_model=TransactionRead)
async def get_transaction(
    transaction_id: str,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Transaction).where(Transaction.id == transaction_id)
    )
    transaction = result.scalar_one_or_none()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transacción no encontrada")
    return transaction


@router.patch("/{transaction_id}", response_model=TransactionRead)
async def update_transaction(
    transaction_id: str,
    data: TransactionUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Transaction).where(Transaction.id == transaction_id)
    )
    transaction = result.scalar_one_or_none()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transacción no encontrada")

    if data.account_id is not None:
        result = await db.execute(
            select(Account).where(Account.id == str(data.account_id))
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Cuenta no encontrada")
        transaction.cuenta_id = str(data.account_id)

    if data.category_id is not None:
        result = await db.execute(
            select(Category).where(Category.id == str(data.category_id))
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Categoría no encontrada")
        transaction.categoria_id = str(data.category_id)

    if data.descripcion is not None:
        transaction.descripcion = data.descripcion
    if data.monto is not None:
        transaction.monto = float(data.monto)
    if data.tipo is not None:
        transaction.es_ingreso = data.tipo
    if data.notas is not None:
        transaction.notas = data.notas

    transaction.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(transaction)
    return transaction


@router.delete("/{transaction_id}", status_code=204)
async def delete_transaction(
    transaction_id: str,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Transaction).where(Transaction.id == transaction_id)
    )
    transaction = result.scalar_one_or_none()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transacción no encontrada")
    await db.delete(transaction)
    await db.commit()
    return None
