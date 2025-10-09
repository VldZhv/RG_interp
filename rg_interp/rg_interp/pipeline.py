"""Оркестратор потоковой обработки."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Callable, Iterable, List, Optional

from .asr_core import ASRCore, ASRResult
from .audio_input import AudioChunk, AudioInput
from .audio_output import AudioOutput
from .buffer_manager import AudioBufferManager
from .config import AppConfig
from .translation import MTService
from .tts_engine import TTSEngine


@dataclass(slots=True)
class PipelineEvent:
    stage: str
    payload: dict


class SpeechPipeline:
    """Высокоуровневый обработчик аудиопотока."""

    def __init__(
        self,
        audio_input: AudioInput,
        buffer_manager: AudioBufferManager,
        asr: ASRCore,
        translator: MTService,
        tts: TTSEngine,
        audio_output: AudioOutput,
        config: Optional[AppConfig] = None,
    ) -> None:
        self.audio_input = audio_input
        self.buffer_manager = buffer_manager
        self.asr = asr
        self.translator = translator
        self.tts = tts
        self.audio_output = audio_output
        self.config = config or AppConfig()
        self._events: List[PipelineEvent] = []

    @property
    def events(self) -> List[PipelineEvent]:
        return list(self._events)

    async def run(self, source: Callable[[], Iterable[float]], sample_rate: int, source_language: str, target_language: str) -> None:
        async def producer() -> None:
            async for chunk in self.audio_input.stream(source, sample_rate):
                chunk.language = source_language
                await self.buffer_manager.put(chunk)
                self._events.append(PipelineEvent("buffer", {"duration": chunk.duration()}))

        async def consumer() -> None:
            while True:
                chunk = await self.buffer_manager.get()
                result = self.asr.transcribe(chunk)
                self._events.append(PipelineEvent("asr", {"text": result.text}))
                translated = self.translator.translate(result.text, result.language, target_language)
                self._events.append(PipelineEvent("mt", {"text": translated}))
                tts_output = self.tts.synthesize(translated, target_language)
                self.audio_output.play(tts_output.samples, tts_output.sample_rate, target_language)
                self._events.append(PipelineEvent("tts", {"duration": tts_output.duration()}))
                if self.buffer_manager.stats().queued_chunks == 0:
                    break

        producer_task = asyncio.create_task(producer())
        consumer_task = asyncio.create_task(consumer())
        await producer_task
        await consumer_task

    def process_texts(self, texts: List[str], source_language: str, target_language: str) -> List[str]:
        """Упрощённая синхронная обработка заранее подготовленных текстов."""

        outputs: List[str] = []
        for text in texts:
            chunk = AudioChunk(samples=self._dummy_samples(len(text)), sample_rate=self.config.audio.sample_rate,
                               language=source_language, metadata={"transcript": text})
            result: ASRResult = self.asr.transcribe(chunk)
            translated = self.translator.translate(result.text, source_language, target_language)
            tts_output = self.tts.synthesize(translated, target_language)
            self.audio_output.play(tts_output.samples, tts_output.sample_rate, target_language)
            outputs.append(translated)
        return outputs

    def _dummy_samples(self, length: int) -> List[float]:
        duration = max(1, length) * 0.05
        num_samples = max(1, int(duration * self.config.audio.sample_rate))
        return [0.0 for _ in range(num_samples)]


__all__ = ["SpeechPipeline", "PipelineEvent"]
