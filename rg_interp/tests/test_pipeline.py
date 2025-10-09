from __future__ import annotations

from rg_interp.asr_core import ASRCore
from rg_interp.audio_output import AudioOutput
from rg_interp.buffer_manager import AudioBufferManager
from rg_interp.audio_input import AudioInput
from rg_interp.pipeline import SpeechPipeline
from rg_interp.translation import MTService
from rg_interp.tts_engine import TTSEngine


def test_process_texts_roundtrip() -> None:
    audio_input = AudioInput()
    buffer_manager = AudioBufferManager()
    asr = ASRCore()
    translator = MTService()
    tts = TTSEngine()
    audio_output = AudioOutput()
    pipeline = SpeechPipeline(audio_input, buffer_manager, asr, translator, tts, audio_output)

    outputs = pipeline.process_texts(["привет", "мир"], "ru", "en")
    assert outputs == ["ПРИВЕТ", "МИР"]
    assert len(audio_output.events) == 2
    assert all(event.language == "en" for event in audio_output.events)
    assert all(len(event.samples) > 0 for event in audio_output.events)
