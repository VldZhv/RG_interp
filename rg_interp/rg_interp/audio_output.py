"""Вывод аудио."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass(slots=True)
class PlaybackEvent:
    language: str
    samples: List[float]
    sample_rate: int


class AudioOutput:
    """Коллектор озвученных сегментов."""

    def __init__(self) -> None:
        self.events: List[PlaybackEvent] = []

    def play(self, samples: List[float], sample_rate: int, language: str) -> PlaybackEvent:
        event = PlaybackEvent(language=language, samples=list(samples), sample_rate=sample_rate)
        self.events.append(event)
        return event

    def mixdown(self) -> List[float]:
        if not self.events:
            return []
        max_len = max(len(event.samples) for event in self.events)
        mixed = [0.0 for _ in range(max_len)]
        for event in self.events:
            for idx, sample in enumerate(event.samples):
                mixed[idx] += sample
        return mixed


__all__ = ["AudioOutput", "PlaybackEvent"]
