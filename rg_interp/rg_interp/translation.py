"""Упрощённый сервис машинного перевода."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Dict


@dataclass(frozen=True)
class TranslationDirection:
    source_lang: str
    target_lang: str


class MTService:
    """Простой переводчик с кэшем."""

    def __init__(self) -> None:
        self._custom_dictionary: Dict[TranslationDirection, Dict[str, str]] = {}

    def register_glossary(self, direction: TranslationDirection, glossary: Dict[str, str]) -> None:
        self._custom_dictionary[direction] = glossary
        self.translate.cache_clear()  # type: ignore[attr-defined]

    @lru_cache(maxsize=512)
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:  # type: ignore[misc]
        direction = TranslationDirection(source_lang, target_lang)
        glossary = self._custom_dictionary.get(direction, {})
        if text in glossary:
            return glossary[text]
        if source_lang == target_lang:
            return text
        if source_lang == "ru" and target_lang == "en":
            return text.upper()
        if source_lang == "en" and target_lang == "ru":
            return text.lower()
        return text[::-1]


__all__ = ["MTService", "TranslationDirection"]
