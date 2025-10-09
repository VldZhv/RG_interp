"""Простой бенчмарк пайплайна."""
from __future__ import annotations

import time

from rg_interp.asr_core import ASRCore
from rg_interp.audio_input import AudioInput
from rg_interp.audio_output import AudioOutput
from rg_interp.buffer_manager import AudioBufferManager
from rg_interp.pipeline import SpeechPipeline
from rg_interp.translation import MTService
from rg_interp.tts_engine import TTSEngine


def main() -> None:
    audio_input = AudioInput()
    buffer_manager = AudioBufferManager()
    asr = ASRCore()
    translator = MTService()
    tts = TTSEngine()
    audio_output = AudioOutput()
    pipeline = SpeechPipeline(audio_input, buffer_manager, asr, translator, tts, audio_output)

    phrases = ["benchmark", "pipeline", "test"]
    start = time.perf_counter()
    pipeline.process_texts(phrases, "en", "ru")
    duration = time.perf_counter() - start
    print(f"Обработка {len(phrases)} фраз заняла {duration:.3f} c")


if __name__ == "__main__":  # pragma: no cover
    main()
