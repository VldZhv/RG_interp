"""Заглушка графического интерфейса."""
from __future__ import annotations


def main() -> None:
    """Точка входа в не реализованный GUI."""
    message = (
        "Графический интерфейс пока не реализован. "
        "Запустите `python -m rg_interp.ui.cli` для работы через консоль."
    )
    print(message)


if __name__ == "__main__":  # pragma: no cover
    main()
