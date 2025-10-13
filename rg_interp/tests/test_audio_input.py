"""Проверки вспомогательных методов AudioInput."""
from __future__ import annotations

import pytest

from rg_interp.audio_input import AudioInput


def test_microphone_generator_requires_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_loader() -> None:
        raise RuntimeError("backend missing")

    monkeypatch.setattr(AudioInput, "_load_audio_backend", staticmethod(fake_loader))

    generator = AudioInput.microphone_generator(sample_rate=16_000, chunk_size=8000)

    with pytest.raises(RuntimeError, match="backend missing"):
        next(iter(generator()))


def test_microphone_generator_rejects_invalid_chunk() -> None:
    with pytest.raises(ValueError):
        AudioInput.microphone_generator(sample_rate=16_000, chunk_size=0)
