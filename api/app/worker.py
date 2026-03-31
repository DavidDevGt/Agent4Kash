import uuid
from datetime import date, datetime
from typing import Optional

import structlog
from arq import create_pool, cron
from arq.connections import RedisSettings
from arq.constants import default_retry_delay
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.config import settings
from app.database import Base
from app.chroma import get_or_create_collection
from app.ollama import OllamaClient
from app.models.transaction import Transaction
from app.models.category import Category
from app.models.budget import Budget

logger = structlog.get_logger()


_engine = None
_session_maker = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = create_async_engine(
            settings.database_url,
            echo=False,
            connect_args={"check_same_thread": False},
        )
    return _engine


def get_session_maker():
    global _session_maker
    if _session_maker is None:
        _session_maker = async_sessionmaker(
            get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _session_maker


async def generar_embedding(ctx, transaction_id: str):
    session_maker = get_session_maker()
    async with session_maker() as session:
        result = await session.execute(
            select(Transaction).where(Transaction.id == transaction_id)
        )
        transaction = result.scalar_one_or_none()
        if not transaction:
            logger.warning("transaccion.no.encontrada", transaction_id=transaction_id)
            return {"error": "Transacción no encontrada"}

        categoria_nombre = transaction.categoria_sugerida or ""
        text_to_embed = (
            f"{transaction.descripcion} {categoria_nombre} "
            f"{transaction.monto} {transaction.fecha}"
        )

        ollama = OllamaClient()
        try:
            embedding = await ollama.embed(
                text=text_to_embed,
                model=settings.ollama_embed_model,
            )

            collection = get_or_create_collection()
            doc_id = str(transaction_id)
            collection.add(
                ids=[doc_id],
                embeddings=[embedding],
                metadatas=[
                    {
                        "fecha": str(transaction.fecha),
                        "monto": float(transaction.monto),
                        "tipo": transaction.tipo,
                        "categoria": categoria_nombre,
                        "account_id": str(transaction.account_id),
                    }
                ],
                documents=[text_to_embed],
            )

            transaction.embedding_generado = True
            await session.commit()

            logger.info(
                "embedding.generado",
                transaction_id=transaction_id,
                dimension=len(embedding),
            )

        except Exception as e:
            logger.warning(
                "embedding.error",
                transaction_id=transaction_id,
                error=str(e),
            )
            return {"error": str(e)}

        finally:
            await ollama.close()

        return {"transaction_id": transaction_id, "dimension": len(embedding)}


async def clasificar_categoria(ctx, transaction_id: str):
    session_maker = get_session_maker()
    async with session_maker() as session:
        result = await session.execute(
            select(Transaction).where(Transaction.id == transaction_id)
        )
        transaction = result.scalar_one_or_none()
        if not transaction:
            logger.warning("transaccion.no.encontrada", transaction_id=transaction_id)
            return {"error": "Transacción no encontrada"}

        result = await session.execute(select(Category))
        categorias = result.scalars().all()
        lista_categorias = [c.nombre for c in categorias]

        collection = get_or_create_collection()
        transacciones_similares = []
        try:
            embedding = await ollama_client.embed(
                text=transaction.descripcion,
                model=settings.ollama_embed_model,
            )
            results = collection.query(
                query_embeddings=[embedding],
                n_results=5,
            )
            if results and results.get("documents") and results["documents"][0]:
                transacciones_similares = results["documents"][0]
        except Exception:
            pass

        categorias_formateadas = (
            ", ".join(lista_categorias) if lista_categorias else "Sin categorías"
        )
        similares_formateadas = (
            "\n".join([f"- {t}" for t in transacciones_similares])
            if transacciones_similares
            else "Sin transacciones previas"
        )

        prompt = f"""Eres un asistente de finanzas personales. Clasifica esta transacción.

Categorías disponibles: {categorias_formateadas}

Transacciones similares previas (para contexto):
{similares_formateadas}

Transacción a clasificar:
- Descripción: {transaction.descripcion}
- Monto: {transaction.monto} {transaction.moneda}
- Tipo: {transaction.tipo}

Responde ÚNICAMENTE con el nombre exacto de la categoría. Sin explicación."""

        ollama = OllamaClient()
        try:
            categoria_nombre = await ollama.chat(
                message=prompt,
                model=settings.ollama_llm_model,
            )
            categoria_nombre = categoria_nombre.strip().strip('"').strip()

            result = await session.execute(
                select(Category).where(Category.nombre.ilike(f"%{categoria_nombre}%"))
            )
            categoria = result.scalar_one_or_none()

            if not categoria:
                categoria = Category(
                    nombre=categoria_nombre,
                    tipo=transaction.tipo,
                )
                session.add(categoria)
                await session.commit()
                await session.refresh(categoria)

            transaction.category_id = categoria.id
            transaction.categoria_sugerida = categoria_nombre
            await session.commit()

            logger.info(
                "categoria.asignada",
                transaction_id=transaction_id,
                categoria=categoria_nombre,
            )

            from app.worker import verificar_presupuesto

            await verificar_presupuesto(ctx, transaction_id)

        except Exception as e:
            logger.warning(
                "clasificacion.error",
                transaction_id=transaction_id,
                error=str(e),
            )
            transaction.categoria_sugerida = "Sin clasificar"
            await session.commit()

        finally:
            await ollama.close()

        return {"transaction_id": transaction_id, "categoria": categoria_nombre}


async def verificar_presupuesto(ctx, transaction_id: str):
    session_maker = get_session_maker()
    async with session_maker() as session:
        result = await session.execute(
            select(Transaction).where(Transaction.id == transaction_id)
        )
        transaction = result.scalar_one_or_none()
        if not transaction or not transaction.category_id:
            return {"alerts": []}

        today = datetime.utcnow()
        periodo = "mensual"
        mes = today.month
        ano = today.year

        result = await session.execute(
            select(Budget).where(
                Budget.category_id == transaction.category_id,
                Budget.periodo == periodo,
                Budget.mes == mes,
                Budget.ano == ano,
            )
        )
        budget = result.scalar_one_or_none()
        if not budget:
            return {"alerts": [], "budget_id": None}

        result = await session.execute(
            select(func.sum(Transaction.monto)).where(
                Transaction.category_id == transaction.category_id,
                Transaction.tipo == "gasto",
                func.strftime("%m", Transaction.fecha) == f"{mes:02d}",
                func.strftime("%Y", Transaction.fecha) == str(ano),
            )
        )
        gastado = result.scalar() or 0.0

        budget.gastado = gastado
        await session.commit()

        porcentaje = float(gastado / budget.limite) if budget.limite > 0 else 0.0

        if porcentaje >= 0.8:
            desde = datetime(ano, mes, 1)
            hasta = datetime(ano, mes, 28) if mes != 2 else datetime(ano, mes, 29)

            if porcentaje >= 1.0:
                logger.critical(
                    "presupuesto.excedido",
                    budget_id=str(budget.id),
                    categoria_id=str(transaction.category_id),
                    porcentaje=porcentaje,
                    gastado=float(gastado),
                    limite=float(budget.limite),
                )
            else:
                logger.warning(
                    "presupuesto.alerta",
                    budget_id=str(budget.id),
                    categoria_id=str(transaction.category_id),
                    porcentaje=porcentaje,
                    gastado=float(gastado),
                    limite=float(budget.limite),
                )

        return {
            "alerts": [],
            "budget_id": str(budget.id),
            "gastado": float(gastado),
            "porcentaje": porcentaje,
        }


async def generar_resumen_mensual(ctx, anio: int, mes: int):
    session_maker = get_session_maker()
    async with session_maker() as session:
        result = await session.execute(
            select(Transaction).where(
                func.strftime("%Y", Transaction.fecha) == str(anio),
                func.strftime("%m", Transaction.fecha) == f"{mes:02d}",
            )
        )
        transacciones = result.scalars().all()

        total_gastado = sum(t.monto for t in transacciones if t.tipo == "gasto")
        total_ingresado = sum(t.monto for t in transacciones if t.tipo == "ingreso")

        result = await session.execute(
            select(Transaction.category_id, func.sum(Transaction.monto))
            .where(
                Transaction.tipo == "gasto",
                func.strftime("%Y", Transaction.fecha) == str(anio),
                func.strftime("%m", Transaction.fecha) == f"{mes:02d}",
            )
            .group_by(Transaction.category_id)
            .order_by(func.sum(Transaction.monto).desc())
            .limit(5)
        )
        top_categorias = result.all()

        collection = get_or_create_collection()
        try:
            embedding = await ollama_client.embed(
                text="gasto inusual monto alto",
                model=settings.ollama_embed_model,
            )
            results = collection.query(
                query_embeddings=[embedding],
                n_results=10,
            )
            transacciones_anomalas = []
            if results and results.get("metadatas") and results["metadatas"][0]:
                for meta in results["metadatas"][0]:
                    if meta.get("fecha", "").startswith(f"{anio}-{mes:02d}"):
                        transacciones_anomalas.append(meta)
        except Exception:
            transacciones_anomalas = []

        prompt = f"""Genera un resumen narrativo en español (máximo 300 palabras) de las finanzas personales del mes {mes}/{anio}.

Datos:
- Total gastado: ${total_gastado:.2f}
- Total ingresado: ${total_ingresado:.2f}
- Número de transacciones: {len(transacciones)}
- Top 5 categorías: {top_categorias}

Transacciones anomalas detectadas: {len(transacciones_anomalas)}

Escribe un resumen conversacional que el usuario pueda entender fácilmente. Incluye insights sobre patrones de gasto."""

        ollama = OllamaClient()
        try:
            resumen = await ollama.chat(
                message=prompt,
                model=settings.ollama_llm_model,
            )

            logger.info(
                "resumen.mensual.generado",
                anio=anio,
                mes=mes,
                transacciones=len(transacciones),
            )

        except Exception as e:
            logger.warning("resumen.error", anio=anio, mes=mes, error=str(e))
            resumen = f"Resumen de {mes}/{anio}: Sin datos disponibles."

        finally:
            await ollama.close()

        return {
            "anio": anio,
            "mes": mes,
            "resumen": resumen,
            "total_gastado": total_gastado,
            "total_ingresado": total_ingresado,
        }


class WorkerSettings:
    functions = [
        generar_embedding,
        clasificar_categoria,
        verificar_presupuesto,
        generar_resumen_mensual,
    ]
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    max_jobs = 10
    job_timeout = 120
    keep_result = 3600
    retry_jobs = True

    @staticmethod
    async def enqueue_verificar_presupuesto(transaction_id: str):
        from app.worker import verificar_presupuesto

        logger.info("encolando.verificacion.presupuesto", transaction_id=transaction_id)


ollama_client = OllamaClient()
