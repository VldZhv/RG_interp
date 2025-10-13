"""Упрощённый модуль распознавания речи."""
from __future__ import annotations

from dataclasses import dataclass
from statistics import fmean
from typing import Callable, Iterable, Optional, Sequence

from .audio_input import AudioChunk
from .logging_utils import get_logger, log_stage


@dataclass(slots=True)
class ASRResult:
    text: str
    language: str
    confidence: float


class ASRCore:
    """Стуб реализации Whisper, адаптированный под тесты."""

    def __init__(self, language_detector: Optional[Callable[[AudioChunk], str]] = None,
                 decoder: Optional[Callable[[AudioChunk], str]] = None) -> None:
        self.language_detector = language_detector or self._default_language_detector
        self.decoder = decoder or self._default_decoder
        self._logger = get_logger("asr")

    def transcribe(self, chunk: AudioChunk) -> ASRResult:
        with log_stage("asr.detect_language", self._logger):
            language = self.language_detector(chunk)
        with log_stage("asr.decode", self._logger, extra={"language": language}):
            text = self.decoder(chunk)
        result = ASRResult(text=text, language=language, confidence=0.9)
        self._logger.info(
            "ASR результат: язык=%s, текст='%s', доверие=%.2f",
            result.language,
            result.text,
            result.confidence,
        )
        return result

    @staticmethod
    def _default_language_detector(chunk: AudioChunk) -> str:
        return chunk.language or chunk.metadata.get("language", "ru")  # type: ignore[arg-type]

    @staticmethod
    def _default_decoder(chunk: AudioChunk) -> str:
        """Грубая имитация распознавания речи для офлайн-тестов.

        Алгоритм не претендует на точность, но использует простые
        характеристики аудиосигнала, чтобы возвращать более осмысленный
        текст, чем заглушка ``"beep"``. Это позволяет пайплайну реагировать
        на реальные изменения аудио: тишина, гудение, шум и голос. Для
        реального распознавания необходимо заменить этот метод на вызов
        полноценной модели ASR.
        """

        hint = chunk.metadata.get("transcript")
        if isinstance(hint, str):
            return hint

        samples = chunk.samples
        if not samples:
            return ""

        language = (chunk.language or chunk.metadata.get("language") or "ru").lower()

        # Средняя абсолютная амплитуда характеризует энергию звука
        mean_amplitude = fmean(abs(value) for value in samples)
        max_amplitude = max(abs(value) for value in samples)
        # Доля пересечений нуля помогает отличать гласные от шумов и согласных
        zero_crossings = _count_zero_crossings(samples)
        zcr = zero_crossings / max(1, len(samples) - 1)

        phrases = _PHRASE_BANK.get(language, _PHRASE_BANK["ru"])

        if mean_amplitude < 1e-4:
            return phrases.silence
        if mean_amplitude < 6e-4:
            return phrases.murmur

        if max_amplitude == 0.0:
            return phrases.silence

        # Монотонные синусоидальные сигналы (например, писк системного бипера)
        # имеют почти постоянную амплитуду и низкую плотность пересечений нуля.
        # Для них отношение средней абсолютной амплитуды к максимальной близко к 2/π
        # (≈0.64), что заметно выше, чем у живой речи, где огибающая постоянно
        # меняется. Такой сигнал не стоит интерпретировать как внятную реплику.
        amplitude_consistency = mean_amplitude / max_amplitude
        if amplitude_consistency > 0.55 and zcr < 0.08 and _has_monotone_envelope(samples):
            return phrases.silence

        duration_factor = max(1, min(4, int(round(chunk.duration() * 2))))
        if zcr < 0.12:
            words = phrases.voiced
        elif zcr < 0.25:
            words = phrases.soft
        else:
            words = phrases.noisy
        index = min(duration_factor - 1, len(words) - 1)
        return words[index]


@dataclass(frozen=True)
class _LanguageTemplates:
    silence: str
    murmur: str
    voiced: Sequence[str]
    soft: Sequence[str]
    noisy: Sequence[str]


def _count_zero_crossings(samples: Iterable[float]) -> int:
    iterator = iter(samples)
    try:
        previous = next(iterator)
    except StopIteration:
        return 0
    crossings = 0
    for current in iterator:
        if previous == 0.0:
            previous = current
            continue
        if current == 0.0:
            previous = current
            continue
        if previous > 0 and current < 0:
            crossings += 1
        elif previous < 0 and current > 0:
            crossings += 1
        previous = current
    return crossings


def _has_monotone_envelope(samples: Sequence[float]) -> bool:
    """Выявляет сигналы с почти неизменной огибающей."""

    if len(samples) < 32:
        return True

    window = max(10, len(samples) // 40)
    averages = []
    for start in range(0, len(samples), window):
        chunk = samples[start:start + window]
        if not chunk:
            continue
        averages.append(fmean(abs(value) for value in chunk))

    if len(averages) < 2:
        return True

    max_avg = max(averages)
    if max_avg == 0.0:
        return True

    min_avg = min(averages)
    variation = (max_avg - min_avg) / max_avg
    return variation < 0.03


_PHRASE_BANK: dict[str, _LanguageTemplates] = {
    "ru": _LanguageTemplates(
        silence="<тишина>",
        murmur="ммм",
        voiced=("угу", "да", "привет", "как дела"),
        soft=("ну", "ага", "хорошо", "я согласен"),
        noisy=("шш", "эй", "слушаю", "повторите")
    ),
    "en": _LanguageTemplates(
        silence="<silence>",
        murmur="hmm",
        voiced=("yeah", "yes", "hello", "how are you"),
        soft=("well", "okay", "alright", "got it"),
        noisy=("psst", "hey", "listening", "please repeat")
    ),
}


__all__ = ["ASRCore", "ASRResult"]
