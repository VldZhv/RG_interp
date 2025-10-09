"""Упрощённый модуль распознавания речи."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from .audio_input import AudioChunk


@dataclass(slots=True)
class ASRResult:
    text: str
    language: str
    confidence: float


class ASRCore:
    """Стуб реализации Whisper, адаптированный под тесты."""

    def __init__(self, language_detector: Optional[Callable[[AudioChunk], str]] = None,
                 decoder: Optional[Callable[[AudioChunk], str]] = None) -> None:
        self.language_detector = language_detector or self._default_language_detector
        self.decoder = decoder or self._default_decoder

    def transcribe(self, chunk: AudioChunk) -> ASRResult:
        language = self.language_detector(chunk)
        text = self.decoder(chunk)
        return ASRResult(text=text, language=language, confidence=0.9)

    @staticmethod
    def _default_language_detector(chunk: AudioChunk) -> str:
        return chunk.language or chunk.metadata.get("language", "ru")  # type: ignore[arg-type]

    @staticmethod
    def _default_decoder(chunk: AudioChunk) -> str:
        hint = chunk.metadata.get("transcript")
        if isinstance(hint, str):
            return hint
        # Простейшее преобразование в текст: длина аудио -> "beep"
        syllables = max(1, int(chunk.duration() * 2))
        return " ".join(["beep"] * syllables)


__all__ = ["ASRCore", "ASRResult"]
