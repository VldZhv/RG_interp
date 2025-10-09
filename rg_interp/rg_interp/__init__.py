"""Пакет RG_interp с упрощёнными реализациями подсистем."""
from __future__ import annotations

from .config import AppConfig, AudioSettings, ModelSettings
from .audio_input import AudioInput, AudioChunk
from .buffer_manager import AudioBufferManager
from .asr_core import ASRCore, ASRResult
from .translation import MTService, TranslationDirection
from .tts_engine import TTSEngine
from .audio_output import AudioOutput
from .pipeline import SpeechPipeline

__all__ = [
    "AppConfig",
    "AudioSettings",
    "ModelSettings",
    "AudioInput",
    "AudioChunk",
    "AudioBufferManager",
    "ASRCore",
    "ASRResult",
    "MTService",
    "TranslationDirection",
    "TTSEngine",
    "AudioOutput",
    "SpeechPipeline",
]
