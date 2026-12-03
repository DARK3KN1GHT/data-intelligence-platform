"""Proteção de endpoints por chave de API."""

from secrets import compare_digest
from typing import Annotated

from fastapi import Header, HTTPException, status

from automacao_dados.api.runtime import get_runtime_settings


def require_api_key(
    x_api_key: Annotated[str | None, Header()] = None,
) -> None:
    """Valida a chave de API conforme o ambiente configurado.

    Desenvolvimento:
        Sem chave configurada, permite acesso local.
        Com chave configurada, exige autenticação.

    Produção:
        Exige uma chave configurada com pelo menos
        32 caracteres e autenticação em cada requisição.
    """
    try:
        runtime = get_runtime_settings()
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Configuração do ambiente inválida.",
        ) from exc

    if runtime.is_production and not runtime.has_valid_production_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Configuração de segurança indisponível.",
        )

    if not runtime.api_key:
        return

    if x_api_key is None or not compare_digest(x_api_key, runtime.api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Chave de API ausente ou inválida.",
            headers={"WWW-Authenticate": "APIKey"},
        )
