"""Консольный интерфейс для демонстрации работы пайплайна."""
from __future__ import annotations

import argparse
import asyncio
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Iterable

from ..config import AppConfig

from ..audio_input import AudioInput
from ..audio_output import AudioOutput
from ..buffer_manager import AudioBufferManager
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


def _parse_device(value: str | None) -> int | str | None:
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="RG_interp CLI")
    parser.add_argument("--mode", choices=["ru-en", "en-ru"], default="ru-en")
    parser.add_argument(
        "--seconds",
        type=float,
        default=0.0,
        help=(
            "Длительность записи в секундах."
            " Для синусоиды по умолчанию используется 3 секунды."
            " Значение 0 включает непрерывный режим."
        ),
    )
    parser.add_argument(
        "--input",
        choices=["microphone", "sine", "wav"],
        default="microphone",
        help="Источник аудио для пайплайна",
    )
    parser.add_argument(
        "--input-file",
        type=Path,
        help="Путь к WAV-файлу для режима --input wav",
    )
    parser.add_argument(
        "--input-device",
        help="Идентификатор устройства ввода sounddevice (опционально)",
    )
    parser.add_argument(
        "--output-device",
        help="Идентификатор устройства вывода sounddevice (опционально)",
    )
    parser.add_argument(
        "--no-playback",
        action="store_true",
        help="Отключить воспроизведение синтезированной речи",
    )
    return parser


def create_pipeline(
    config: AppConfig,
    *,
    enable_playback: bool = False,
    output_device: int | str | None = None,
) -> SpeechPipeline:
    chunk_size = max(1, int(config.audio.sample_rate * config.audio.chunk_duration))
    audio_input = AudioInput(chunk_size=chunk_size)
    buffer_manager = AudioBufferManager(max_duration=config.audio.buffer_duration)
    asr = ASRCore()
    translator = MTService()
    tts = TTSEngine(sample_rate=config.audio.sample_rate)
    audio_output = AudioOutput(
        realtime_playback=enable_playback,
        device=output_device,
        channels=config.audio.channels,
    )
    return SpeechPipeline(audio_input, buffer_manager, asr, translator, tts, audio_output, config)


def main(args: Iterable[str] | None = None) -> None:
    parser = build_parser()
    namespace = parser.parse_args(args)
    config = AppConfig.load()
    setup_logging(level=logging.INFO)
    ensure_models_downloaded()
    pipeline = create_pipeline(
        config,
        enable_playback=not namespace.no_playback,
        output_device=_parse_device(namespace.output_device),
    )

    mode = namespace.mode
    source_lang, target_lang = mode.split("-")
    chunk_size = pipeline.audio_input.chunk_size

    if namespace.input == "sine":
        sine_generator = AudioInput.sine_generator()
        duration = namespace.seconds if namespace.seconds > 0 else 3.0
        total_samples = int(duration * config.audio.sample_rate)
        if total_samples <= 0:
            raise ValueError("Параметр --seconds должен быть положительным")

        def limited_generator() -> Iterable[float]:
            produced = 0
            for sample in sine_generator():
                if produced >= total_samples:
                    break
                produced += 1
                yield sample

        source = limited_generator
    elif namespace.input == "wav":
        if namespace.input_file is None:
            parser.error("Для режима wav необходимо указать путь через --input-file")
        wav_generator, wav_sample_rate = AudioInput.wav_file_generator(
            namespace.input_file,
            chunk_size=chunk_size,
        )
        if wav_sample_rate != config.audio.sample_rate:
            raise ValueError(
                "Частота дискретизации WAV-файла должна совпадать с настройкой приложения"
                f" (ожидалось {config.audio.sample_rate} Гц, получено {wav_sample_rate} Гц)"
            )

        def limited_wav() -> Iterable[float]:
            sample_limit = (
                int(namespace.seconds * wav_sample_rate)
                if namespace.seconds > 0
                else None
            )
            produced = 0
            for sample in wav_generator():
                if sample_limit is not None and produced >= sample_limit:
                    break
                produced += 1
                yield sample

        source = wav_generator if namespace.seconds <= 0 else limited_wav
    else:
        generator = AudioInput.microphone_generator(
            sample_rate=config.audio.sample_rate,
            chunk_size=chunk_size,
            channels=config.audio.channels,
            device=_parse_device(namespace.input_device),
        )

        def limited_microphone() -> Iterable[float]:
            duration = namespace.seconds if namespace.seconds > 0 else None
            sample_limit = (
                int(duration * config.audio.sample_rate) if duration is not None else None
            )
            produced = 0
            for sample in generator():
                if sample_limit is not None and produced >= sample_limit:
                    break
                produced += 1
                yield sample

        source = generator if namespace.seconds <= 0 else limited_microphone

    async def run_pipeline() -> None:
        await pipeline.run(source, config.audio.sample_rate, source_lang, target_lang)

    try:
        asyncio.run(run_pipeline())
    except KeyboardInterrupt:
        print("Получен сигнал остановки. Завершение работы...")
    for event in pipeline.events:
        print(f"[{event.stage}] {event.payload}")


if __name__ == "__main__":  # pragma: no cover
    main()
