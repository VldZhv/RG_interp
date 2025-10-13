"""Консольный интерфейс для демонстрации работы пайплайна."""
from __future__ import annotations

import argparse
import asyncio
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Iterable

from ..audio_input import AudioInput
from ..audio_output import AudioOutput
from ..buffer_manager import AudioBufferManager
from ..config import AppConfig
from ..asr_core import ASRCore
from ..translation import MTService
from ..tts_engine import TTSEngine
from ..pipeline import SpeechPipeline
from ..scripts.download_models import main as download_models
from ..logging_utils import setup_logging



def ensure_models_downloaded(
    cache_dir: Path | None = None,
    download_fn: Callable[[], Path | None] | None = None,
) -> Path:
    """Готовит директорию с моделями перед запуском пайплайна.

    Parameters
    ----------
    cache_dir
        Каталог, где ожидаются модели. По умолчанию используется ``.cache/models``.
    download_fn
        Функция, запускающая загрузку моделей. Используется для подмены в тестах.

    Returns
    -------
    Path
        Фактический каталог с моделями.
    """

    if cache_dir is None:
        cache_dir = Path(".cache/models")
    marker = cache_dir / ".download_complete"
    if marker.exists():
        print(f"Модели уже подготовлены: {cache_dir}")
        return cache_dir

    print("Модели не найдены. Запускаю загрузку…")
    if download_fn is None:
        download_fn = download_models
    result = download_fn()
    if result is not None:
        cache_dir = Path(result)
        marker = cache_dir / ".download_complete"
    if not marker.exists():
        raise RuntimeError(
            "Загрузка моделей не создала маркер завершения. Проверьте download_models."
        )
    print(f"Модели успешно подготовлены: {cache_dir}")
    return cache_dir


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="RG_interp CLI")
    parser.add_argument("--mode", choices=["ru-en", "en-ru"], default="ru-en")
    parser.add_argument("--seconds", type=int, default=3, help="Длительность тестового сигнала")
    return parser


def create_pipeline(config: AppConfig) -> SpeechPipeline:
    audio_input = AudioInput()
    buffer_manager = AudioBufferManager()
    asr = ASRCore()
    translator = MTService()
    tts = TTSEngine(sample_rate=config.audio.sample_rate)
    audio_output = AudioOutput()
    return SpeechPipeline(audio_input, buffer_manager, asr, translator, tts, audio_output, config)


def main(args: Iterable[str] | None = None) -> None:
    parser = build_parser()
    namespace = parser.parse_args(args)
    config = AppConfig.load()
    setup_logging(level=logging.INFO)
    ensure_models_downloaded()
    pipeline = create_pipeline(config)

    mode = namespace.mode
    source_lang, target_lang = mode.split("-")
    sine_generator = AudioInput.sine_generator()

    total_samples = int(namespace.seconds * config.audio.sample_rate)
    if total_samples <= 0:
        raise ValueError("Параметр --seconds должен быть положительным")

    def limited_generator() -> Iterable[float]:
        produced = 0
        for sample in sine_generator():
            if produced >= total_samples:
                break
            produced += 1
            yield sample

    async def run_pipeline() -> None:
        await pipeline.run(limited_generator, config.audio.sample_rate, source_lang, target_lang)

    asyncio.run(run_pipeline())
    for event in pipeline.events:
        print(f"[{event.stage}] {event.payload}")


if __name__ == "__main__":  # pragma: no cover
    main()
