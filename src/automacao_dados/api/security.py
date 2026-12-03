"""Proteção opcional por chave de API para ambiente local e de demonstração."""

import os
from secrets import compare_digest
from typing import Annotated

from fastapi import Header, HTTPException, status


def require_api_key(
    x_api_key: Annotated[str | None, Header()] = None,
) -> None:
    """Exige chave quando DATA_INTELLIGENCE_API_KEY está configurada.

    Sem chave configurada, permite uso local para manter compatibilidade.
    Isso NÃO é uma autenticação multiusuário pronta para produção.
    """
    configured = os.environ.get("DATA_INTELLIGENCE_API_KEY", "")
    if not configured:
        return
    if x_api_key is None or not compare_digest(x_api_key, configured):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Chave de API ausente ou inválida.",
            headers={"WWW-Authenticate": "APIKey"},
        )
