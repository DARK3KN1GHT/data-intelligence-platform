"""Configurações de caminhos e execução da plataforma."""

import os
from dataclasses import dataclass
from pathlib import Path


def resolve_project_root() -> Path:
    """Resolve a raiz local ou configurada para o contêiner."""
    configured = os.environ.get("DATA_INTELLIGENCE_PROJECT_ROOT", "").strip()

    if configured:
        return Path(configured).expanduser().resolve()

    return Path(__file__).resolve().parents[2]


PROJECT_ROOT = resolve_project_root()


@dataclass(frozen=True, slots=True)
class Settings:
    project_root: Path = PROJECT_ROOT
    log_level: str = "INFO"

    @property
    def data_dir(self) -> Path:
        return self.project_root / "data"

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def processed_dir(self) -> Path:
        return self.data_dir / "processed"

    @property
    def reports_dir(self) -> Path:
        return self.data_dir / "reports"

    @property
    def logs_dir(self) -> Path:
        return self.project_root / "logs"


settings = Settings()
