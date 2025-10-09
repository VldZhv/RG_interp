"""Асинхронная очередь аудиосегментов."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Deque, Optional

import asyncio

from .audio_input import AudioChunk


@dataclass(slots=True)
class BufferStats:
    queued_chunks: int
    total_duration: float


class AudioBufferManager:
    """Менеджер очереди аудио с возможностью усечения по времени."""

    def __init__(self, max_duration: float = 15.0) -> None:
        self._queue: asyncio.Queue[AudioChunk] = asyncio.Queue()
        self._history: Deque[AudioChunk] = deque()
        self.max_duration = max_duration

    async def put(self, chunk: AudioChunk) -> None:
        await self._queue.put(chunk)
        self._history.append(chunk)
        self._prune_history()

    async def get(self) -> AudioChunk:
        chunk = await self._queue.get()
        self._queue.task_done()
        return chunk

    def _prune_history(self) -> None:
        duration = sum(ch.duration() for ch in self._history)
        while self._history and duration > self.max_duration:
            oldest = self._history.popleft()
            duration -= oldest.duration()

    def stats(self) -> BufferStats:
        duration = sum(ch.duration() for ch in self._history)
        return BufferStats(queued_chunks=self._queue.qsize(), total_duration=duration)

    def latest_language(self) -> Optional[str]:
        for chunk in reversed(self._history):
            if chunk.language:
                return chunk.language
        return None


__all__ = ["AudioBufferManager", "BufferStats"]
