"""Проверки вспомогательных методов AudioInput."""
from __future__ import annotations

import struct
import wave
from pathlib import Path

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


def _write_wav(path: Path, sample_rate: int, samples: list[int], channels: int = 1) -> None:
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(channels)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(struct.pack("<" + "h" * len(samples), *samples))


def test_wav_file_generator_reads_mono(tmp_path: Path) -> None:
    wav_path = tmp_path / "mono.wav"
    sample_rate = 16_000
    raw_samples = [0, 1024, -1024, 32767, -32768]
    _write_wav(wav_path, sample_rate, raw_samples)

    generator, detected_rate = AudioInput.wav_file_generator(wav_path, chunk_size=2)

    assert detected_rate == sample_rate
    floats = list(generator())
    expected = [value / 32768.0 for value in raw_samples]
    assert floats == pytest.approx(expected)


def test_wav_file_generator_averages_stereo(tmp_path: Path) -> None:
    wav_path = tmp_path / "stereo.wav"
    sample_rate = 16_000
    left = [32767, -32768]
    right = [-32768, 32767]
    interleaved = [value for pair in zip(left, right) for value in pair]
    _write_wav(wav_path, sample_rate, interleaved, channels=2)

    generator, _ = AudioInput.wav_file_generator(wav_path, chunk_size=4)
    floats = list(generator())

    expected = [((l / 32768.0) + (r / 32768.0)) / 2 for l, r in zip(left, right)]
    assert floats == pytest.approx(expected)
