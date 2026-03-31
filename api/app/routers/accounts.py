from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.account import Account


class AccountCreate(BaseModel):
    nombre: str = Field(..., min_length=1)
    tipo: str = Field(..., pattern="^(efectivo|tarjeta|banco|inversion)$")
    saldo_inicial: float = Field(default=0.0)
    moneda: str = Field(default="MXN")
    color: Optional[str] = None
    icono: Optional[str] = None
    notas: Optional[str] = None


class AccountUpdate(BaseModel):
    nombre: Optional[str] = None
    tipo: Optional[str] = None
    saldo_inicial: Optional[float] = None
    saldo_actual: Optional[float] = None
    moneda: Optional[str] = None
    color: Optional[str] = None
    icono: Optional[str] = None
    notas: Optional[str] = None
    activa: Optional[bool] = None


class AccountResponse(BaseModel):
    id: int
    nombre: str
    tipo: str
    saldo_inicial: float
    saldo_actual: float
    moneda: str
    color: Optional[str]
    icono: Optional[str]
    notas: Optional[str]
    activa: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


router = APIRouter(prefix="/cuentas", tags=["cuentas"])


@router.post("", response_model=AccountResponse, status_code=201)
async def create_account(
    data: AccountCreate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Account).where(Account.nombre == data.nombre))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=400, detail="Ya existe una cuenta con ese nombre"
        )

    account = Account(
        nombre=data.nombre,
        tipo=data.tipo,
        saldo_inicial=data.saldo_inicial,
        saldo_actual=data.saldo_inicial,
        moneda=data.moneda,
        color=data.color,
        icono=data.icono,
        notas=data.notas,
    )
    db.add(account)
    await db.commit()
    await db.refresh(account)
    return account


@router.get("", response_model=list[AccountResponse])
async def list_accounts(
    activa: Optional[bool] = True,
    db: AsyncSession = Depends(get_db),
):
    query = select(Account)
    if activa is not None:
        query = query.where(Account.activa == (1 if activa else 0))
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{account_id}", response_model=AccountResponse)
async def get_account(
    account_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")
    return account


@router.patch("/{account_id}", response_model=AccountResponse)
async def update_account(
    account_id: int,
    data: AccountUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")

    if data.nombre is not None:
        result = await db.execute(select(Account).where(Account.nombre == data.nombre))
        if result.scalar_one_or_none() and result.scalar_one_or_none().id != account_id:
            raise HTTPException(
                status_code=400, detail="Ya existe otra cuenta con ese nombre"
            )
        account.nombre = data.nombre

    if data.tipo is not None:
        account.tipo = data.tipo
    if data.saldo_inicial is not None:
        account.saldo_inicial = data.saldo_inicial
    if data.saldo_actual is not None:
        account.saldo_actual = data.saldo_actual
    if data.moneda is not None:
        account.moneda = data.moneda
    if data.color is not None:
        account.color = data.color
    if data.icono is not None:
        account.icono = data.icono
    if data.notas is not None:
        account.notas = data.notas
    if data.activa is not None:
        account.activa = 1 if data.activa else 0

    account.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(account)
    return account


@router.delete("/{account_id}", status_code=204)
async def delete_account(
    account_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")
    account.activa = 0
    await db.commit()
    return None
