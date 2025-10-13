"""Потоковый модуль захвата аудио."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import AsyncIterator, Callable, Iterable, List, Optional, Tuple

import asyncio
import math
from types import ModuleType

from .logging_utils import get_logger, log_stage


@dataclass(slots=True)
class AudioChunk:
    """Небольшой фрагмент аудио."""

    samples: List[float]
    sample_rate: int
    language: Optional[str] = None
    metadata: dict[str, object] = field(default_factory=dict)

    def duration(self) -> float:
        return len(self.samples) / float(self.sample_rate)


class AudioInput:
    """Абстракция источника аудио."""

    def __init__(self, chunk_size: int = 8000) -> None:
        self.chunk_size = chunk_size
        self._logger = get_logger("audio_input")

    async def stream(self, source: Callable[[], Iterable[float]], sample_rate: int) -> AsyncIterator[AudioChunk]:
        """Асинхронно читает данные из источника и формирует чанки."""

        loop = asyncio.get_running_loop()
        iterator = iter(source())
        self._logger.info(
            "Старт потокового чтения: chunk_size=%s, sample_rate=%s", self.chunk_size, sample_rate
        )

        async def read_chunk() -> Optional[AudioChunk]:
            with log_stage("audio_input.read", self._logger):
                data = await loop.run_in_executor(None, self._read_samples, iterator)
            if data is None:
                return None
            return AudioChunk(samples=data, sample_rate=sample_rate)

        while True:
            chunk = await read_chunk()
            if chunk is None:
                break
            self._logger.debug(
                "Получен чанк: %s семплов, длительность %.3f с",
                len(chunk.samples),
                chunk.duration(),
            )
            yield chunk

    def _read_samples(self, iterator: Iterable[float]) -> Optional[List[float]]:
        data: List[float] = []
        try:
            for _ in range(self.chunk_size):
                data.append(next(iterator))  # type: ignore[arg-type]
        except StopIteration:
            if not data:
                self._logger.info("Источник аудио завершил работу")
                return None
        return data

    @staticmethod
    def sine_generator(frequency: float = 440.0, sample_rate: int = 16_000) -> Callable[[], Iterable[float]]:
        """Создаёт бесконечный генератор синусоиды для тестов."""

        def generator() -> Iterable[float]:
            step = 0
            while True:
                value = math.sin(2 * math.pi * frequency * step / sample_rate)
                yield value
                step += 1

        return generator

    @staticmethod
    def _load_audio_backend() -> Tuple[ModuleType, ModuleType]:
        """Подгружает модули sounddevice и numpy по требованию."""

        try:  # pragma: no cover - зависит от окружения разработчика
            import sounddevice as sd
        except ImportError as exc:  # pragma: no cover - исключение важно для пользователя
            raise RuntimeError(
                "Для работы с микрофоном требуется установить пакет 'sounddevice'."
            ) from exc
        try:  # pragma: no cover - зависит от окружения разработчика
            import numpy as np
        except ImportError as exc:  # pragma: no cover - исключение важно для пользователя
            raise RuntimeError(
                "Для работы с микрофоном требуется установить пакет 'numpy'."
            ) from exc
        return sd, np

    @staticmethod
    def microphone_generator(
        sample_rate: int,
        chunk_size: int,
        channels: int = 1,
        device: int | str | None = None,
    ) -> Callable[[], Iterable[float]]:
        """Создаёт генератор, транслирующий поток с реального микрофона."""

        if chunk_size <= 0:
            raise ValueError("Размер чанка для микрофона должен быть положительным")
        logger = get_logger("audio_input.microphone")

        def generator() -> Iterable[float]:
            sd, np = AudioInput._load_audio_backend()
            scale = 1.0 / 32768.0
            dtype = "int16"
            logger.info(
                "Открытие микрофона: sample_rate=%s, chunk_size=%s, channels=%s, device=%s",
                sample_rate,
                chunk_size,
                channels,
                device,
            )
            try:
                with sd.InputStream(
                    samplerate=sample_rate,
                    channels=channels,
                    dtype=dtype,
                    blocksize=chunk_size,
                    device=device,
                ) as stream:
                    while True:
                        data, overflowed = stream.read(chunk_size)
                        if overflowed:
                            logger.warning("Переполнение буфера ввода: %s", overflowed)
                        chunk = np.asarray(data, dtype=np.float32)
                        if channels > 1:
                            chunk = chunk.mean(axis=1)
                        else:
                            chunk = chunk.reshape(-1)
                        chunk *= scale
                        for sample in chunk:
                            yield float(sample)
            except KeyboardInterrupt:
                logger.info("Чтение с микрофона остановлено пользователем")

        return generator


__all__ = ["AudioChunk", "AudioInput"]
