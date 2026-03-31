from datetime import date, datetime
from decimal import Decimal
from typing import Optional, Literal
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class BudgetCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    category_id: UUID
    limite: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    periodo: Literal["mensual", "semanal", "anual"]
    anio: int = Field(default_factory=lambda: date.today().year)
    mes: Optional[int] = Field(None, ge=1, le=12)


class BudgetStatus(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    budget_id: UUID
    categoria: str
    limite: Decimal
    gastado: Decimal
    porcentaje: float
    alerta: bool
    excedido: bool


class BudgetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    category_id: UUID
    limite: Decimal
    periodo: str
    anio: int
    mes: Optional[int]
    created_at: datetime


class BudgetUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    limite: Optional[Decimal] = Field(None, gt=0, max_digits=12, decimal_places=2)
    mes: Optional[int] = Field(None, ge=1, le=12)
