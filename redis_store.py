"""Integração opcional com RedisJSON."""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd


def publish_to_redis(summary: pd.DataFrame, key: str = "avaliacao_bairro_cidade_alfa") -> bool:
    """Publica resumo no RedisJSON. Retorna False se Redis não estiver configurado."""
    host = os.getenv("REDIS_HOST")
    if not host:
        print("Redis não configurado; os artefatos locais foram mantidos.")
        return False

    try:
        import redis
        client = redis.Redis(
            host=host,
            port=int(os.getenv("REDIS_PORT", "6379")),
            username=os.getenv("REDIS_USERNAME", "default"),
            password=os.getenv("REDIS_PASSWORD"),
            db=int(os.getenv("REDIS_DB", "0")),
            decode_responses=True,
            socket_connect_timeout=5,
        )
        client.ping()
        client.json().set(key, "$", summary.to_dict(orient="records"))
        print(f"Resumo publicado no RedisJSON: {key}")
        return True
    except Exception as exc:
        print(f"Não foi possível publicar no Redis: {exc}")
        return False
