from datetime import datetime
from decimal import Decimal
from typing import Optional, Literal
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class AccountCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    nombre: str = Field(..., min_length=1, max_length=100)
    tipo: Literal["efectivo", "debito", "credito", "ahorro", "inversion"]
    balance_inicial: Decimal = Field(
        default=Decimal("0"), max_digits=12, decimal_places=2
    )
    moneda: str = Field(default="GTQ", max_length=3)


class AccountRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    nombre: str
    tipo: Literal["efectivo", "debito", "credito", "ahorro", "inversion"]
    balance_inicial: Decimal
    balance_actual: Decimal
    moneda: str
    created_at: datetime


class AccountUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    nombre: Optional[str] = Field(None, min_length=1, max_length=100)
    tipo: Optional[Literal["efectivo", "debito", "credito", "ahorro", "inversion"]] = (
        None
    )
    balance_inicial: Optional[Decimal] = Field(None, max_digits=12, decimal_places=2)
    moneda: Optional[str] = Field(None, max_length=3)
