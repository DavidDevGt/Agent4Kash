from datetime import datetime
from uuid import uuid4
from sqlalchemy import Column, String, Float, DateTime, Text
from sqlalchemy.orm import relationship

from app.database import Base


class Account(Base):
    __tablename__ = "cuentas"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    nombre = Column(String(255), nullable=False, unique=True)
    tipo = Column(String(50), nullable=False)
    saldo_inicial = Column(Float, default=0.0, nullable=False)
    saldo_actual = Column(Float, default=0.0, nullable=False)
    moneda = Column(String(10), default="GTQ", nullable=False)
    color = Column(String(20), nullable=True)
    icono = Column(String(50), nullable=True)
    notas = Column(Text, nullable=True)
    activa = Column(String(10), default="true", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    transacciones = relationship(
        "Transaction", back_populates="cuenta", cascade="all, delete-orphan"
    )
