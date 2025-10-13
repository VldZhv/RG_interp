"""Синтез речи на основе простых сигналов."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

import math

from .logging_utils import get_logger


@dataclass(slots=True)
class TTSOutput:
    samples: List[float]
    sample_rate: int

    def duration(self) -> float:
        return len(self.samples) / float(self.sample_rate)


class TTSEngine:
    """Простейший синтезатор: тон с амплитудной модуляцией текста."""

    def __init__(self, sample_rate: int = 16_000) -> None:
        self.sample_rate = sample_rate
        self._logger = get_logger("tts")

    def synthesize(self, text: str, language: str) -> TTSOutput:
        length = max(1, len(text))
        duration = min(3.0, 0.1 * length)
        num_samples = max(1, int(duration * self.sample_rate))
        base_freq = 220 if language == "ru" else 330
        self._logger.info(
            "Синтез речи: язык=%s, длина текста=%s, длительность=%.2f с",
            language,
            len(text),
            duration,
        )
        samples: List[float] = []
        for idx in range(num_samples):
            t = idx / self.sample_rate
            envelope = 0.5 * (1 + math.sin(2 * math.pi * (length % 5 + 1) * t))
            value = math.sin(2 * math.pi * base_freq * t) * envelope
            samples.append(float(value))
        self._logger.debug("Сгенерировано %s сэмплов", len(samples))
        return TTSOutput(samples=samples, sample_rate=self.sample_rate)

    def preview(self, text: str, language: str) -> Tuple[int, float]:
        output = self.synthesize(text, language)
        return len(output.samples), output.duration()


__all__ = ["TTSEngine", "TTSOutput"]
