from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.budget import Budget
from app.models.category import Category


class BudgetCreate(BaseModel):
    categoria_id: int
    limite: float = Field(..., gt=0)
    mes: int = Field(..., ge=1, le=12)
    ano: int = Field(..., ge=2000, le=2100)
    alerta_porcentaje: int = Field(default=80, ge=0, le=100)
    notas: Optional[str] = None


class BudgetUpdate(BaseModel):
    limite: Optional[float] = None
    gastado: Optional[float] = None
    alerta_porcentaje: Optional[int] = None
    notas: Optional[str] = None


class BudgetResponse(BaseModel):
    id: int
    categoria_id: int
    limite: float
    gastado: float
    mes: int
    ano: int
    alerta_porcentaje: int
    notas: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


router = APIRouter(prefix="/presupuestos", tags=["presupuestos"])


@router.post("", response_model=BudgetResponse, status_code=201)
async def create_budget(
    data: BudgetCreate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Category).where(Category.id == data.categoria_id))
    categoria = result.scalar_one_or_none()
    if not categoria:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")

    result = await db.execute(
        select(Budget).where(
            and_(
                Budget.categoria_id == data.categoria_id,
                Budget.mes == data.mes,
                Budget.ano == data.ano,
            )
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=400,
            detail="Ya existe un presupuesto para esta categoría en el mes indicado",
        )

    budget = Budget(
        categoria_id=data.categoria_id,
        limite=data.limite,
        mes=data.mes,
        ano=data.ano,
        alerta_porcentaje=data.alerta_porcentaje,
        notas=data.notas,
    )
    db.add(budget)
    await db.commit()
    await db.refresh(budget)
    return budget


@router.get("", response_model=list[BudgetResponse])
async def list_budgets(
    mes: Optional[int] = None,
    ano: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(Budget)
    if mes is not None:
        query = query.where(Budget.mes == mes)
    if ano is not None:
        query = query.where(Budget.ano == ano)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{budget_id}", response_model=BudgetResponse)
async def get_budget(
    budget_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Budget).where(Budget.id == budget_id))
    budget = result.scalar_one_or_none()
    if not budget:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")
    return budget


@router.patch("/{budget_id}", response_model=BudgetResponse)
async def update_budget(
    budget_id: int,
    data: BudgetUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Budget).where(Budget.id == budget_id))
    budget = result.scalar_one_or_none()
    if not budget:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")

    if data.limite is not None:
        budget.limite = data.limite
    if data.gastado is not None:
        budget.gastado = data.gastado
    if data.alerta_porcentaje is not None:
        budget.alerta_porcentaje = data.alerta_porcentaje
    if data.notas is not None:
        budget.notas = data.notas

    budget.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(budget)
    return budget


@router.delete("/{budget_id}", status_code=204)
async def delete_budget(
    budget_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Budget).where(Budget.id == budget_id))
    budget = result.scalar_one_or_none()
    if not budget:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")
    await db.delete(budget)
    await db.commit()
    return None
