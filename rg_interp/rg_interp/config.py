"""Настройки приложения RG_interp."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional

try:  # Python ≥3.11
    import tomllib  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - fallback на старые версии
    import tomli as tomllib  # type: ignore


@dataclass
class AudioSettings:
    """Параметры устройств ввода/вывода."""

    sample_rate: int = 16_000
    channels: int = 1
    chunk_duration: float = 0.5  # секунды
    buffer_duration: float = 45.0  # суммарная длительность буфера в секундах


@dataclass
class ModelSettings:
    """Параметры используемых ML моделей."""

    asr_model: str = "stub"
    mt_model_ru_en: str = "stub"
    mt_model_en_ru: str = "stub"
    tts_voice_en: str = "stub"
    tts_voice_ru: str = "stub"


@dataclass
class AppConfig:
    """Корневая конфигурация приложения."""

    audio: AudioSettings = field(default_factory=AudioSettings)
    models: ModelSettings = field(default_factory=ModelSettings)
    ui_theme: str = "dark"

    @classmethod
    def load(cls, path: Optional[Path] = None) -> "AppConfig":
        """Загружает конфигурацию из TOML-файла."""

        if path is None:
            path = Path("config.toml")
        if not path.exists():
            return cls()
        with path.open("rb") as fh:
            data: Dict[str, Any] = tomllib.load(fh)
        return cls(
            audio=AudioSettings(**data.get("audio", {})),
            models=ModelSettings(**data.get("models", {})),
            ui_theme=data.get("ui_theme", "dark"),
        )


__all__ = ["AppConfig", "AudioSettings", "ModelSettings"]
