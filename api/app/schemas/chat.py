from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class ChatMessage(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    mensaje: str = Field(..., min_length=1, max_length=2000)
    incluir_contexto_financiero: bool = True


class ChatResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    respuesta: str
    transacciones_referenciadas: list[UUID]
    tokens_usados: Optional[int] = None
    tiempo_ms: int
