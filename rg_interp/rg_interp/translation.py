"""Упрощённый сервис машинного перевода."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Dict

from .logging_utils import get_logger


@dataclass(frozen=True)
class TranslationDirection:
    source_lang: str
    target_lang: str


class MTService:
    """Простой переводчик с кэшем."""

    def __init__(self) -> None:
        self._custom_dictionary: Dict[TranslationDirection, Dict[str, str]] = {}
        self._logger = get_logger("mt")

    def register_glossary(self, direction: TranslationDirection, glossary: Dict[str, str]) -> None:
        self._custom_dictionary[direction] = glossary
        self.translate.cache_clear()  # type: ignore[attr-defined]
        self._logger.info(
            "Обновлён глоссарий: %s -> %s (%s записей)",
            direction.source_lang,
            direction.target_lang,
            len(glossary),
        )

    @lru_cache(maxsize=512)
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:  # type: ignore[misc]
        direction = TranslationDirection(source_lang, target_lang)
        glossary = self._custom_dictionary.get(direction, {})
        if text in glossary:
            self._logger.info(
                "Перевод по глоссарию: '%s' (%s -> %s)", text, source_lang, target_lang
            )
            return glossary[text]
        if source_lang == target_lang:
            self._logger.info("Языки совпадают, текст возвращён без изменений")
            return text
        if source_lang == "ru" and target_lang == "en":
            self._logger.debug("Используется stub ru->en перевод")
            return text.upper()
        if source_lang == "en" and target_lang == "ru":
            self._logger.debug("Используется stub en->ru перевод")
            return text.lower()
        reversed_text = text[::-1]
        self._logger.warning(
            "Неизвестное направление %s -> %s, применяется обратный текст", source_lang, target_lang
        )
        return reversed_text


__all__ = ["MTService", "TranslationDirection"]
