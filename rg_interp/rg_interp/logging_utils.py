"""Утилиты конфигурации логирования для RG_interp."""
from __future__ import annotations

import logging
from contextlib import contextmanager
from time import perf_counter
from typing import Iterator, Optional

DEFAULT_LOGGER_NAME = "rg_interp"
DEFAULT_LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"


def setup_logging(level: int = logging.INFO, logger_name: str = DEFAULT_LOGGER_NAME) -> logging.Logger:
    """Инициализирует базовую конфигурацию логирования.

    Функция настраивает root-логгер, чтобы сообщения можно было
    отслеживать как в консоли, так и через внешние обработчики.
    Возвращает экземпляр логгера приложения для дальнейшего использования.
    """

    logging.basicConfig(level=level, format=DEFAULT_LOG_FORMAT)
    return logging.getLogger(logger_name)


@contextmanager
def log_stage(
    stage: str,
    logger: Optional[logging.Logger] = None,
    *,
    extra: Optional[dict[str, object]] = None,
) -> Iterator[None]:
    """Контекстный менеджер для логирования этапов конвейера.

    Он пишет сообщение о старте этапа, отслеживает длительность и
    фиксирует ошибки, сохраняя информацию о том, где именно произошёл сбой.
    """

    logger = logger or logging.getLogger(DEFAULT_LOGGER_NAME)
    details = f" ({extra})" if extra else ""
    logger.info("Начало этапа '%s'%s", stage, details)
    started_at = perf_counter()
    try:
        yield
    except Exception:
        logger.exception("Ошибка на этапе '%s'", stage)
        raise
    else:
        elapsed = perf_counter() - started_at
        logger.info("Этап '%s' завершён за %.3f с", stage, elapsed)


def get_logger(name: str) -> logging.Logger:
    """Возвращает именованный логгер, связанный с пространством RG_interp."""

    return logging.getLogger(f"{DEFAULT_LOGGER_NAME}.{name}")


__all__ = ["setup_logging", "log_stage", "get_logger"]
