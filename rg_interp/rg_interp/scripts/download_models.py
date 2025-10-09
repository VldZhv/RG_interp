"""Заглушка загрузки моделей."""
from __future__ import annotations

from pathlib import Path


def main() -> Path:
    cache_dir = Path(".cache/models")
    cache_dir.mkdir(parents=True, exist_ok=True)
    (cache_dir / "README.txt").write_text(
        "Модели будут скачаны здесь.", encoding="utf-8"
    )
    marker = cache_dir / ".download_complete"
    marker.write_text("downloaded", encoding="utf-8")
    print(f"Каталог для моделей подготовлен: {cache_dir}")
    return cache_dir


if __name__ == "__main__":  # pragma: no cover
    main()
