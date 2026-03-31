import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings


_client = None


def get_chroma_client():
    global _client
    if _client is None:
        _client = chromadb.HttpClient(
            host=settings.chroma_host,
            port=settings.chroma_port,
            settings=ChromaSettings(
                chroma_server_http_port=settings.chroma_port,
                anonymized_telemetry_enabled=False,
            ),
        )
    return _client


def get_or_create_collection():
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=settings.chroma_collection,
        metadata={"description": "Transacciones financieras"},
    )


async def init_chroma():
    client = get_chroma_client()
    client.get_or_create_collection(
        name=settings.chroma_collection,
        metadata={"description": "Transacciones financieras"},
    )


async def close_chroma():
    global _client
    if _client is not None:
        _client = None
