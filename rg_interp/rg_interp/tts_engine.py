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
        """Генерирует плавный голосовой сигнал на основе текста."""

        clean_text = text.strip()
        if not clean_text:
            duration = 0.2
            silence_samples = int(self.sample_rate * duration)
            self._logger.info(
                "Синтез речи: язык=%s, длина текста=%s, длительность=%.2f с",
                language,
                0,
                duration,
            )
            return TTSOutput(samples=[0.0] * silence_samples, sample_rate=self.sample_rate)

        units = [word for word in clean_text.split() if word]
        if not units:
            units = list(clean_text)

        def _unit_duration(unit: str) -> float:
            base = 0.09
            extra = 0.02 * min(len(unit), 10)
            return min(0.45, base + extra)

        unit_durations = [_unit_duration(unit) for unit in units]
        pauses = max(0, len(units) - 1) * 0.03
        planned_duration = sum(unit_durations) + pauses

        self._logger.info(
            "Синтез речи: язык=%s, длина текста=%s, длительность=%.2f с",
            language,
            len(text),
            planned_duration,
        )

        base_freq = 190 if language == "ru" else 210
        sustain_level = 0.7
        attack = 0.12
        decay = 0.18
        release = 0.22

        def _adsr(progress: float) -> float:
            if progress <= 0.0 or progress >= 1.0:
                return 0.0
            if progress < attack:
                return progress / attack
            if progress < attack + decay:
                decay_progress = (progress - attack) / decay
                return 1.0 - (1.0 - sustain_level) * decay_progress
            if progress > 1.0 - release:
                release_progress = (progress - (1.0 - release)) / release
                return max(0.0, sustain_level * (1.0 - release_progress))
            return sustain_level

        samples: List[float] = []
        phase_fundamental = 0.0
        phase_second = 0.0
        phase_third = 0.0

        for index, (unit, unit_duration) in enumerate(zip(units, unit_durations)):
            unit_samples = max(1, int(self.sample_rate * unit_duration))
            checksum = sum(ord(char) for char in unit)
            tone_offset = ((checksum % 9) - 4) * 0.035
            unit_freq = base_freq * (1.0 + tone_offset)
            for sample_idx in range(unit_samples):
                progress = sample_idx / max(1, unit_samples - 1)
                envelope = _adsr(progress)
                vibrato = 0.02 * math.sin(2 * math.pi * progress)
                freq = unit_freq * (1.0 + vibrato)
                increment = 2 * math.pi * freq / self.sample_rate
                phase_fundamental += increment
                phase_second += 2 * increment
                phase_third += 3 * increment
                raw_sample = (
                    0.55 * math.sin(phase_fundamental)
                    + 0.28 * math.sin(phase_second)
                    + 0.12 * math.sin(phase_third)
                )
                value = max(-1.0, min(1.0, raw_sample * envelope * 0.85))
                samples.append(float(value))
            if index != len(units) - 1:
                pause_samples = int(self.sample_rate * 0.03)
                samples.extend(0.0 for _ in range(pause_samples))

        self._logger.debug("Сгенерировано %s сэмплов", len(samples))
        return TTSOutput(samples=samples, sample_rate=self.sample_rate)

    def preview(self, text: str, language: str) -> Tuple[int, float]:
        output = self.synthesize(text, language)
        return len(output.samples), output.duration()


__all__ = ["TTSEngine", "TTSOutput"]
