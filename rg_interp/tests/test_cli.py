"""Тесты для CLI-инструментов."""
from __future__ import annotations

from pathlib import Path

import pytest

from rg_interp.ui.cli import ensure_models_downloaded


def test_ensure_models_downloaded_triggers_download(tmp_path: Path) -> None:
    models_dir = tmp_path / "models"
    called = False

    def fake_download() -> Path:
        nonlocal called
        called = True
        models_dir.mkdir(parents=True, exist_ok=True)
        marker = models_dir / ".download_complete"
        marker.write_text("ok", encoding="utf-8")
        return models_dir

    result = ensure_models_downloaded(cache_dir=models_dir, download_fn=fake_download)

    assert called, "Ожидалось, что загрузчик будет вызван"
    assert result == models_dir


def test_ensure_models_downloaded_raises_if_marker_missing(tmp_path: Path) -> None:
    models_dir = tmp_path / "models"

    def fake_download() -> None:  # type: ignore[return-value]
        models_dir.mkdir(parents=True, exist_ok=True)

    with pytest.raises(RuntimeError):
        ensure_models_downloaded(cache_dir=models_dir, download_fn=fake_download)


def test_ensure_models_downloaded_skips_when_marker_exists(tmp_path: Path) -> None:
    models_dir = tmp_path / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    marker = models_dir / ".download_complete"
    marker.write_text("ok", encoding="utf-8")

    def fake_download() -> None:  # type: ignore[return-value]
        raise AssertionError("Загрузчик не должен вызываться, когда маркер существует")

    result = ensure_models_downloaded(cache_dir=models_dir, download_fn=fake_download)

    assert result == models_dir
