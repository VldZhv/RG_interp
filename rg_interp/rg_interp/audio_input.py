"""Потоковый модуль захвата аудио."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import AsyncIterator, Callable, Iterable, List, Optional

import asyncio
import math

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


__all__ = ["AudioChunk", "AudioInput"]
