"""Упрощённый модуль распознавания речи."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from .audio_input import AudioChunk
from .logging_utils import get_logger, log_stage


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
        self._logger = get_logger("asr")

    def transcribe(self, chunk: AudioChunk) -> ASRResult:
        with log_stage("asr.detect_language", self._logger):
            language = self.language_detector(chunk)
        with log_stage("asr.decode", self._logger, extra={"language": language}):
            text = self.decoder(chunk)
        result = ASRResult(text=text, language=language, confidence=0.9)
        self._logger.info(
            "ASR результат: язык=%s, текст='%s', доверие=%.2f",
            result.language,
            result.text,
            result.confidence,
        )
        return result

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
