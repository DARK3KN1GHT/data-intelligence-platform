"""Configurações de execução e segurança da plataforma."""

import os
from dataclasses import dataclass
from typing import Literal

Environment = Literal["development", "production"]


@dataclass(frozen=True, slots=True)
class RuntimeSettings:
    """Configurações carregadas das variáveis de ambiente."""

    environment: Environment
    api_key: str

    @property
    def is_production(self) -> bool:
        """Informa se o sistema está em modo de produção."""
        return self.environment == "production"

    @property
    def has_valid_production_key(self) -> bool:
        """Verifica o tamanho mínimo da chave de produção."""
        return len(self.api_key) >= 32


def get_runtime_settings() -> RuntimeSettings:
    """Lê e valida as configurações atuais do ambiente."""
    environment = (
        os.environ.get(
            "DATA_INTELLIGENCE_ENV",
            "development",
        )
        .strip()
        .lower()
    )

    if environment not in {"development", "production"}:
        raise ValueError(
            "DATA_INTELLIGENCE_ENV deve ser 'development' ou 'production'."
        )

    api_key = os.environ.get(
        "DATA_INTELLIGENCE_API_KEY",
        "",
    )

    return RuntimeSettings(
        environment=environment,
        api_key=api_key,
    )
