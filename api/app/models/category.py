from datetime import datetime
from uuid import uuid4
from sqlalchemy import Column, String, Integer, Text, DateTime
from sqlalchemy.orm import relationship

from app.database import Base


class Category(Base):
    __tablename__ = "categorias"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    nombre = Column(String(255), nullable=False, unique=True)
    tipo = Column(String(20), nullable=False)
    color = Column(String(20), nullable=True)
    icono = Column(String(50), nullable=True)
    padre_id = Column(String(36), nullable=True)
    es_presupuesto = Column(String(10), default="false", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    transacciones = relationship("Transaction", back_populates="categoria")
