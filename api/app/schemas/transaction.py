from datetime import date, datetime
from decimal import Decimal
from typing import Optional, Literal
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class TransactionCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    descripcion: str = Field(..., min_length=1, max_length=500)
    monto: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    fecha: date = Field(default_factory=date.today)
    tipo: Literal["gasto", "ingreso"] = "gasto"
    account_id: UUID
    category_id: Optional[UUID] = None
    notas: Optional[str] = Field(None, max_length=1000)


class TransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    descripcion: str
    monto: Decimal
    fecha: date
    tipo: Literal["gasto", "ingreso"]
    account_id: UUID
    category_id: Optional[UUID] = None
    notas: Optional[str] = None
    created_at: datetime
    categoria_sugerida: Optional[str] = None
    embedding_generado: bool = False


class TransactionUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    descripcion: Optional[str] = Field(None, min_length=1, max_length=500)
    monto: Optional[Decimal] = Field(None, gt=0, max_digits=12, decimal_places=2)
    fecha: Optional[date] = None
    tipo: Optional[Literal["gasto", "ingreso"]] = None
    account_id: Optional[UUID] = None
    category_id: Optional[UUID] = None
    notas: Optional[str] = Field(None, max_length=1000)


class TransactionFilter(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    desde: Optional[date] = None
    hasta: Optional[date] = None
    categoria: Optional[str] = None
    tipo: Optional[Literal["gasto", "ingreso"]] = None
    monto_min: Optional[Decimal] = Field(None, ge=0, max_digits=12, decimal_places=2)
    monto_max: Optional[Decimal] = Field(None, ge=0, max_digits=12, decimal_places=2)
    q: Optional[str] = Field(None, description="Búsqueda semántica")
    limit: int = Field(50, ge=1, le=200)
    offset: int = Field(0, ge=0)
