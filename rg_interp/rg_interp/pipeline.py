"""Оркестратор потоковой обработки."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable, List, Optional

from .asr_core import ASRCore, ASRResult
from .audio_input import AudioChunk, AudioInput
from .audio_output import AudioOutput
from .buffer_manager import AudioBufferManager
from .config import AppConfig
from .logging_utils import get_logger, log_stage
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
        self._logger = get_logger("pipeline")
        self._text_log_path = Path("logs/pipeline_text.log")
        self._text_log_path.parent.mkdir(parents=True, exist_ok=True)

    @property
    def events(self) -> List[PipelineEvent]:
        return list(self._events)

    async def run(self, source: Callable[[], Iterable[float]], sample_rate: int, source_language: str, target_language: str) -> None:
        async def producer() -> None:
            source_name = getattr(source, "__name__", source.__class__.__name__)
            self._logger.info(
                "Запуск захвата аудио: источник=%s, частота=%s Гц", source_name, sample_rate
            )
            async for chunk in self.audio_input.stream(source, sample_rate):
                chunk.language = source_language
                with log_stage(
                    "buffer.put",
                    self._logger,
                    extra={"duration": round(chunk.duration(), 3), "language": source_language},
                ):
                    await self.buffer_manager.put(chunk)
                self._events.append(PipelineEvent("buffer", {"duration": chunk.duration()}))
            # Сигнализируем потребителю о завершении источника специальным чанком
            await self.buffer_manager.put(
                AudioChunk(
                    samples=[],
                    sample_rate=sample_rate,
                    language=source_language,
                    metadata={"end_of_stream": True},
                )
            )

        async def consumer() -> None:
            while True:
                self._logger.debug("Ожидание данных из буфера")
                chunk = await self.buffer_manager.get()
                if chunk.metadata.get("end_of_stream"):
                    self._logger.info("Получен сигнал завершения аудиопотока")
                    break
                with log_stage("asr", self._logger, extra={"language": chunk.language}):
                    result = self.asr.transcribe(chunk)
                self._events.append(PipelineEvent("asr", {"text": result.text}))
                self._append_text_log("ASR", result.text)

                with log_stage(
                    "mt",
                    self._logger,
                    extra={"source_lang": result.language, "target_lang": target_language},
                ):
                    translated = self.translator.translate(result.text, result.language, target_language)
                self._events.append(PipelineEvent("mt", {"text": translated}))
                self._append_text_log("MT", translated)

                with log_stage("tts", self._logger, extra={"language": target_language}):
                    tts_output = self.tts.synthesize(translated, target_language)
                with log_stage("audio_output", self._logger, extra={"language": target_language}):
                    self.audio_output.play(tts_output.samples, tts_output.sample_rate, target_language)
                self._events.append(PipelineEvent("tts", {"duration": tts_output.duration()}))

                stats = self.buffer_manager.stats()
                self._logger.debug(
                    "Состояние очереди: %s чанков, длительность %.3f с",
                    stats.queued_chunks,
                    stats.total_duration,
                )

        self._logger.info(
            "Старт конвейера: source_lang=%s, target_lang=%s", source_language, target_language
        )
        producer_task = asyncio.create_task(producer())
        consumer_task = asyncio.create_task(consumer())
        await producer_task
        await consumer_task
        self._logger.info("Конвейер завершён")

    def process_texts(self, texts: List[str], source_language: str, target_language: str) -> List[str]:
        """Упрощённая синхронная обработка заранее подготовленных текстов."""

        outputs: List[str] = []
        for text in texts:
            self._logger.info(
                "Обработка предзаписанного текста длиной %s символов", len(text)
            )
            chunk = AudioChunk(
                samples=self._dummy_samples(len(text)),
                sample_rate=self.config.audio.sample_rate,
                language=source_language,
                metadata={"transcript": text},
            )
            with log_stage("asr", self._logger, extra={"mode": "offline"}):
                result: ASRResult = self.asr.transcribe(chunk)
            with log_stage("mt", self._logger, extra={"mode": "offline"}):
                translated = self.translator.translate(result.text, source_language, target_language)
            with log_stage("tts", self._logger, extra={"mode": "offline"}):
                tts_output = self.tts.synthesize(translated, target_language)
            with log_stage("audio_output", self._logger, extra={"mode": "offline"}):
                self.audio_output.play(tts_output.samples, tts_output.sample_rate, target_language)
            outputs.append(translated)
        return outputs

    def _dummy_samples(self, length: int) -> List[float]:
        duration = max(1, length) * 0.05
        num_samples = max(1, int(duration * self.config.audio.sample_rate))
        return [0.0 for _ in range(num_samples)]

    def _append_text_log(self, stage: str, text: str) -> None:
        """Сохраняет распознанные и переведённые тексты в отдельный файл."""

        if not text:
            return
        timestamp = datetime.now().isoformat(timespec="seconds")
        entry = f"{timestamp} [{stage}] {text}\n"
        try:
            with self._text_log_path.open("a", encoding="utf-8") as log_file:
                log_file.write(entry)
        except OSError:
            self._logger.exception("Не удалось записать текстовый лог")


__all__ = ["SpeechPipeline", "PipelineEvent"]
