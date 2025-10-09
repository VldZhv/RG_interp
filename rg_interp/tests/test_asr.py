from __future__ import annotations

from rg_interp.asr_core import ASRCore
from rg_interp.audio_input import AudioChunk


def test_transcribe_uses_metadata_transcript() -> None:
    chunk = AudioChunk(samples=[0.0] * 16000, sample_rate=16000,
                       metadata={"transcript": "привет", "language": "ru"})
    result = ASRCore().transcribe(chunk)
    assert result.text == "привет"
    assert result.language == "ru"
