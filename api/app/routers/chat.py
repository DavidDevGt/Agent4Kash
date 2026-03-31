from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta

from app.database import get_db
from app.schemas.chat import ChatMessage, ChatResponse
from app.models.transaction import Transaction
from app.models.category import Category
from app.models.budget import Budget
from app.chroma import get_or_create_collection
from app.ollama import ollama_client


router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(
    data: ChatMessage,
    db: AsyncSession = Depends(get_db),
):
    start_time = datetime.utcnow()
    transacciones_referenciadas: list[UUID] = []

    if data.incluir_contexto_financiero:
        collection = get_or_create_collection()
        try:
            embedding = await ollama_client.embed(data.mensaje)
            results = collection.query(
                query_embeddings=[embedding],
                n_results=8,
            )
            if results and results.get("ids") and results["ids"][0]:
                for doc_id in results["ids"][0]:
                    try:
                        transacciones_referenciadas.append(UUID(doc_id))
                    except ValueError:
                        pass
        except Exception:
            pass

        result = await db.execute(
            select(Transaction).where(Transaction.id.in_(transacciones_referenciadas))
            if transacciones_referenciadas
            else select(Transaction).limit(0)
        )
        transacciones = result.scalars().all()

        result = await db.execute(
            select(Budget).where(
                Budget.mes == datetime.utcnow().month,
                Budget.ano == datetime.utcnow().year,
            )
        )
        presupuestos = result.scalars().all()

        cutoff = datetime.utcnow() - timedelta(hours=48)
        result = await db.execute(
            select(Transaction).where(
                Transaction.tipo == "gasto",
                Transaction.fecha >= cutoff,
            )
        )
        transacciones_recientes = result.scalars().all()

        transacciones_formateadas = []
        for t in transacciones[:8]:
            transacciones_formateadas.append(
                f"- {t.fecha}: {t.descripcion} - ${t.monto} ({t.tipo})"
            )

        presupuestos_formateados = []
        for p in presupuestos:
            cat = await db.execute(select(Category).where(Category.id == p.category_id))
            categoria = cat.scalar_one_or_none()
            if categoria:
                porcentaje = float(p.gastado / p.limite) if p.limite > 0 else 0
                presupuestos_formateados.append(
                    f"- {categoria.nombre}: ${p.gastado}/${p.limite} ({porcentaje * 100:.0f}%)"
                )

        alertas = []
        for t in transacciones_recientes:
            if t.monto > 500:
                alertas.append(f"- Gasto inusual: {t.descripcion} ${t.monto}")

        hoy = datetime.utcnow().strftime("%Y-%m-%d")
        system_prompt = f"""Eres el agente financiero personal de tu usuario. Tienes acceso a su historial de gastos y conoces sus patrones.

Contexto financiero actual:
- Fecha: {hoy}
- Transacciones relevantes encontradas: {chr(10).join(transacciones_formateadas) if transacciones_formateadas else "Sin transacciones"}
- Estado de presupuestos: {chr(10).join(presupuestos_formateados) if presupuestos_formateados else "Sin presupuestos"}
- Alertas activas: {chr(10).join(alertas) if alertas else "Sin alertas"}

Responde en español, de forma directa y concisa. Si no tienes suficiente información para responder con precisión, dilo explícitamente. No inventes montos ni fechas. Usa solo los datos del contexto."""

    else:
        system_prompt = """Eres el agente financiero personal de tu usuario. Responde en español de forma directa y concisa."""

    try:
        respuesta = await ollama_client.chat(
            message=data.mensaje,
            system_prompt=system_prompt,
        )
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail="El servicio de IA no está disponible. Intenta de nuevo más tarde.",
        )

    tiempo_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

    return ChatResponse(
        respuesta=respuesta,
        transacciones_referenciadas=transacciones_referenciadas,
        tokens_usados=None,
        tiempo_ms=tiempo_ms,
    )
