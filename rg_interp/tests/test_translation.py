from __future__ import annotations

from rg_interp.translation import MTService, TranslationDirection


def test_glossary_overrides_default_translation() -> None:
    mt = MTService()
    direction = TranslationDirection("ru", "en")
    mt.register_glossary(direction, {"привет": "hello"})
    assert mt.translate("привет", "ru", "en") == "hello"
    # По умолчанию переводит в верхний регистр
    assert mt.translate("мир", "ru", "en") == "МИР"


def test_cache_is_used() -> None:
    mt = MTService()
    first = mt.translate("test", "en", "ru")
    second = mt.translate("test", "en", "ru")
    assert first is second
