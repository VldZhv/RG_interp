from __future__ import annotations

import math

from rg_interp.asr_core import ASRCore
from rg_interp.audio_input import AudioChunk


def test_transcribe_uses_metadata_transcript() -> None:
    chunk = AudioChunk(samples=[0.0] * 16000, sample_rate=16000,
                       metadata={"transcript": "привет", "language": "ru"})
    result = ASRCore().transcribe(chunk)
    assert result.text == "привет"
    assert result.language == "ru"


def test_decoder_keeps_voiced_speech_like_signal() -> None:
    samples = [
        (1.0 if (idx // 400) % 2 == 0 else 0.8)
        * math.sin(2 * math.pi * 120 * idx / 16_000)
        for idx in range(16_000)
    ]
    chunk = AudioChunk(samples=samples, sample_rate=16_000, language="ru")

    result = ASRCore().transcribe(chunk)

    assert result.text != "<тишина>"


def test_decoder_filters_monotone_beep_to_silence() -> None:
    samples = [math.sin(2 * math.pi * 440 * idx / 16_000) for idx in range(16_000)]
    chunk = AudioChunk(samples=samples, sample_rate=16_000, language="ru")

    result = ASRCore().transcribe(chunk)

    assert result.text == "<тишина>"
