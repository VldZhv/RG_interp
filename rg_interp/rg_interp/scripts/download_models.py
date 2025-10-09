"""Скрипт скачивания и проверки ML-моделей."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
from importlib import resources as importlib_resources
import json
import os
from pathlib import Path
import tempfile
from typing import BinaryIO, Iterable, Iterator, List, MutableMapping, Sequence
from urllib import request
from urllib.parse import urlparse


# Базовый манифест из трёх небольших файлов. Он подходит для тестов и
# демонстрации работы утилиты. Для боевого использования рекомендуется
# переопределять манифест через переменную окружения
# ``RG_INTERP_MODELS_MANIFEST``.
DEFAULT_MANIFEST: Sequence[MutableMapping[str, str]] = (
    {
        "name": "whisper-small-stub",
        "url": "package://rg_interp.scripts.default_models/asr/sample_text.txt",
        "path": "asr/sample_text.txt",
    },
    {
        "name": "opus-mt-ru-en-stub",
        "url": "package://rg_interp.scripts.default_models/mt/sample_translations.json",
        "path": "mt/ru-en/sample_translations.json",
    },
    {
        "name": "tts-ru-stub",
        "url": "package://rg_interp.scripts.default_models/tts/sample_tts.txt",
        "path": "tts/ru/sample_tts.txt",
    },
)


class DownloadError(RuntimeError):
    """Обёртка над ошибками скачивания."""


@dataclass(frozen=True)
class ModelResource:
    """Описание одной модели или вспомогательного файла."""

    name: str
    url: str
    relative_path: Path
    sha256: str | None = None
    size: int | None = None

    @classmethod
    def from_mapping(cls, data: MutableMapping[str, str]) -> "ModelResource":
        if "name" not in data or "url" not in data:
            raise ValueError("Каждый элемент манифеста должен содержать поля 'name' и 'url'.")
        path_value = data.get("path") or data.get("relative_path")
        if not path_value:
            raise ValueError("Для ресурса необходимо указать путь 'path' или 'relative_path'.")
        sha256 = data.get("sha256")
        size_value = data.get("size")
        size = int(size_value) if isinstance(size_value, (int, str)) and str(size_value).isdigit() else None
        return cls(
            name=str(data["name"]),
            url=str(data["url"]),
            relative_path=Path(str(path_value)),
            sha256=str(sha256) if sha256 else None,
            size=size,
        )


def _load_manifest(entries: Iterable[MutableMapping[str, str]]) -> List[ModelResource]:
    return [ModelResource.from_mapping(dict(entry)) for entry in entries]


def _verify_checksum(path: Path, expected_sha: str) -> bool:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(64 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest().lower() == expected_sha.lower()


@contextmanager
def _open_resource_stream(resource: ModelResource) -> Iterator[BinaryIO]:
    parsed = urlparse(resource.url)

    if parsed.scheme in {"http", "https"}:
        try:
            with request.urlopen(resource.url) as response:
                yield response  # type: ignore[misc]
            return
        except OSError as exc:  # pragma: no cover - сетевые ошибки сложно воспроизвести в тестах
            raise DownloadError(f"Не удалось скачать {resource.name}: {exc}") from exc

    if parsed.scheme == "file":
        path = Path(parsed.path)
        try:
            with path.open("rb") as handle:
                yield handle
            return
        except OSError as exc:
            raise DownloadError(f"Не удалось открыть локальный файл для {resource.name}: {exc}") from exc

    if parsed.scheme == "package":
        if not parsed.netloc:
            raise DownloadError(
                f"Некорректный URL '{resource.url}' для {resource.name}: отсутствует имя пакета."
            )
        package = parsed.netloc
        relative_path = parsed.path.lstrip("/")
        if not relative_path:
            raise DownloadError(
                f"Некорректный URL '{resource.url}' для {resource.name}: отсутствует путь к ресурсу."
            )
        try:
 codex/fix-download-error-for-whisper-small-stub-bskex8
            resource_root = importlib_resources.files(package)

        except (ImportError, ModuleNotFoundError, AttributeError) as exc:
            raise DownloadError(
                f"Не удалось найти пакет '{package}' для {resource.name}: {exc}"
            ) from exc
codex/fix-download-error-for-whisper-small-stub-bskex8
        resource_path = resource_root.joinpath(relative_path)
        if not resource_path.exists():
            raise DownloadError(
                f"Ресурс '{relative_path}' в пакете '{package}' для {resource.name} не найден."
            )
        with importlib_resources.as_file(resource_path) as materialized_path:
            if not materialized_path.is_file():
                raise DownloadError(
                    f"Ресурс '{relative_path}' в пакете '{package}' для {resource.name} не является файлом."
                )
            with materialized_path.open("rb") as handle:
                yield handle

        return

    raise DownloadError(
        f"Протокол из URL '{resource.url}' для {resource.name} не поддерживается."
    )


def _download_file(resource: ModelResource, cache_dir: Path) -> Path:
    target = cache_dir / resource.relative_path
    target.parent.mkdir(parents=True, exist_ok=True)

    if target.exists() and resource.sha256:
        if _verify_checksum(target, resource.sha256):
            print(f"Модель {resource.name} уже загружена (SHA256 совпадает).")
            return target
        print(f"Хэш для {resource.name} не совпал — перекачиваем.")
        target.unlink()

    print(f"Скачиваю {resource.name} из {resource.url}")
    chunk_size = 64 * 1024
    hasher = hashlib.sha256() if resource.sha256 else None
    downloaded = 0
    with tempfile.NamedTemporaryFile(delete=False, dir=target.parent) as tmp_file:
        tmp_path = Path(tmp_file.name)
        with _open_resource_stream(resource) as stream:
            while True:
                chunk = stream.read(chunk_size)
                if not chunk:
                    break
                tmp_file.write(chunk)
                downloaded += len(chunk)
                if hasher is not None:
                    hasher.update(chunk)

    if resource.size is not None and downloaded != resource.size:
        tmp_path.unlink(missing_ok=True)
        raise DownloadError(
            f"Размер скачанного файла для {resource.name} отличается от ожидаемого: {downloaded} != {resource.size}."
        )

    if resource.sha256 is not None:
        digest = hasher.hexdigest() if hasher else ""
        if digest.lower() != resource.sha256.lower():
            tmp_path.unlink(missing_ok=True)
            raise DownloadError(
                f"Контрольная сумма SHA256 для {resource.name} не совпала: {digest} != {resource.sha256}."
            )

    tmp_path.replace(target)
    return target


def _manifest_from_env() -> Iterable[MutableMapping[str, str]] | None:
    manifest_path = os.getenv("RG_INTERP_MODELS_MANIFEST")
    if not manifest_path:
        return None
    path = Path(manifest_path)
    if not path.exists():
        raise FileNotFoundError(f"Указанный манифест {manifest_path} не найден.")
    text = path.read_text(encoding="utf-8")
    data = json.loads(text)
    if not isinstance(data, list):
        raise ValueError("Манифест должен быть списком объектов.")
    return [dict(item) for item in data]


def main() -> Path:
    cache_dir = Path(".cache/models")
    cache_dir.mkdir(parents=True, exist_ok=True)

    manifest_data = _manifest_from_env() or [dict(item) for item in DEFAULT_MANIFEST]
    resources = _load_manifest(manifest_data)

    downloaded: List[dict[str, str]] = []
    for resource in resources:
        target = _download_file(resource, cache_dir)
        downloaded.append({
            "name": resource.name,
            "path": str(target.relative_to(cache_dir)),
        })

    readme_path = cache_dir / "README.txt"
    readme_path.write_text(
        "Каталог с загруженными моделями для RG_interp.\n"
        "Файлы скачиваются через скрипт rg_interp.scripts.download_models.",
        encoding="utf-8",
    )

    marker = cache_dir / ".download_complete"
    marker.write_text(
        json.dumps({"resources": downloaded}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Каталог для моделей подготовлен: {cache_dir}")
    return cache_dir


if __name__ == "__main__":  # pragma: no cover
    main()
