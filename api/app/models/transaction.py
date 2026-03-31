from datetime import datetime
from uuid import uuid4
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Transaction(Base):
    __tablename__ = "transacciones"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    descripcion = Column(Text, nullable=False)
    monto = Column(Float, nullable=False)
    fecha = Column(DateTime, default=datetime.utcnow, nullable=False)
    cuenta_id = Column(String(36), ForeignKey("cuentas.id"), nullable=False)
    categoria_id = Column(String(36), ForeignKey("categorias.id"), nullable=True)
    embedding_id = Column(String(100), nullable=True)
    es_ingreso = Column(String(10), default="gasto", nullable=False)
    notas = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    cuenta = relationship("Account", back_populates="transacciones")
    categoria = relationship("Category", back_populates="transacciones")
