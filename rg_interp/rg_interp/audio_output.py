"""Вывод аудио."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Optional

from .logging_utils import get_logger


@dataclass(slots=True)
class PlaybackEvent:
    language: str
    samples: List[float]
    sample_rate: int


class AudioOutput:
    """Коллектор озвученных сегментов и опциональный вывод на устройство."""

    def __init__(
        self,
        realtime_playback: bool = False,
        device: int | str | None = None,
        channels: int = 1,
    ) -> None:
        self.events: List[PlaybackEvent] = []
        self._logger = get_logger("audio_output")
        self._realtime_playback = realtime_playback
        self._device = device
        self._channels = channels
        self._backend_loaded = False
        self._backend_error = False
        self._sd: Optional[Any] = None
        self._np: Optional[Any] = None

    def play(self, samples: List[float], sample_rate: int, language: str) -> PlaybackEvent:
        event = PlaybackEvent(language=language, samples=list(samples), sample_rate=sample_rate)
        self.events.append(event)
        self._logger.info(
            "Добавлено событие воспроизведения: язык=%s, сэмплов=%s", language, len(samples)
        )
        if self._realtime_playback and samples:
            self._play_realtime(samples, sample_rate)
        return event

    def mixdown(self) -> List[float]:
        if not self.events:
            self._logger.warning("Попытка микширования при пустом списке событий")
            return []
        max_len = max(len(event.samples) for event in self.events)
        mixed = [0.0 for _ in range(max_len)]
        for event in self.events:
            for idx, sample in enumerate(event.samples):
                mixed[idx] += sample
        self._logger.debug("Микширование завершено: итоговых сэмплов=%s", len(mixed))
        return mixed

    def _play_realtime(self, samples: List[float], sample_rate: int) -> None:
        if self._backend_error:
            return
        if not self._backend_loaded:
            try:  # pragma: no cover - зависит от окружения
                import sounddevice as sd
                import numpy as np
            except ImportError as exc:  # pragma: no cover - важно для пользователя
                self._logger.error(
                    "Невозможно воспроизвести звук: отсутствуют зависимости sounddevice/numpy (%s)",
                    exc,
                )
                self._backend_error = True
                return
            self._sd = sd
            self._np = np
            self._backend_loaded = True
        assert self._sd is not None  # для mypy
        assert self._np is not None

        array = self._np.asarray(samples, dtype=self._np.float32)
        if self._channels > 1:
            array = self._np.repeat(array[:, None], self._channels, axis=1)
        self._logger.debug(
            "Старт воспроизведения: sample_rate=%s, channels=%s, device=%s",
            sample_rate,
            self._channels,
            self._device,
        )
        try:
            self._sd.play(array, samplerate=sample_rate, device=self._device, blocking=True)
        except Exception as exc:  # pragma: no cover - зависит от устройства пользователя
            self._logger.error("Ошибка воспроизведения: %s", exc)
            self._backend_error = True


__all__ = ["AudioOutput", "PlaybackEvent"]
