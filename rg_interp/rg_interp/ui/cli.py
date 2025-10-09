"""Консольный интерфейс для демонстрации работы пайплайна."""
from __future__ import annotations

import argparse
import asyncio
from typing import Iterable

from ..audio_input import AudioInput
from ..audio_output import AudioOutput
from ..buffer_manager import AudioBufferManager
from ..config import AppConfig
from ..asr_core import ASRCore
from ..translation import MTService
from ..tts_engine import TTSEngine
from ..pipeline import SpeechPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="RG_interp CLI")
    parser.add_argument("--mode", choices=["ru-en", "en-ru"], default="ru-en")
    parser.add_argument("--seconds", type=int, default=3, help="Длительность тестового сигнала")
    return parser


def create_pipeline(config: AppConfig) -> SpeechPipeline:
    audio_input = AudioInput()
    buffer_manager = AudioBufferManager()
    asr = ASRCore()
    translator = MTService()
    tts = TTSEngine(sample_rate=config.audio.sample_rate)
    audio_output = AudioOutput()
    return SpeechPipeline(audio_input, buffer_manager, asr, translator, tts, audio_output, config)


def main(args: Iterable[str] | None = None) -> None:
    parser = build_parser()
    namespace = parser.parse_args(args)
    config = AppConfig.load()
    pipeline = create_pipeline(config)

    mode = namespace.mode
    source_lang, target_lang = mode.split("-")
    generator = AudioInput.sine_generator()

    async def run_pipeline() -> None:
        await pipeline.run(generator, config.audio.sample_rate, source_lang, target_lang)

    asyncio.run(run_pipeline())
    for event in pipeline.events:
        print(f"[{event.stage}] {event.payload}")


if __name__ == "__main__":  # pragma: no cover
    main()
