from datetime import datetime
from uuid import uuid4
from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship

from app.database import Base


class Budget(Base):
    __tablename__ = "presupuestos"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    categoria_id = Column(String(36), ForeignKey("categorias.id"), nullable=False)
    limite = Column(Float, nullable=False)
    gastado = Column(Float, default=0.0, nullable=False)
    mes = Column(Integer, nullable=False)
    ano = Column(Integer, nullable=False)
    alerta_porcentaje = Column(Integer, default=80, nullable=False)
    notas = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    categoria = relationship("Category")
