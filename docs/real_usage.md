# Режим «живого» запуска

До последнего времени проект комплектовался демонстрационным CLI, который брал аудио
не с микрофона, а из синусоидального генератора. Теперь `rg_interp/rg_interp/ui/cli.py`
умеет работать с реальным устройством захвата: в нём появилось переключение источника
(`--input microphone|sine`), поддержка выбора устройств (`--input-device`,
`--output-device`) и параметр `--no-playback` для отключения звукового выхода.

## Что требуется для реального ввода

Чтобы запустить систему с живым аудиопотоком, нужно предоставить объекту
`SpeechPipeline` источник данных, который будет выдавать последовательность
нормализованных PCM-сэмплов (float в диапазоне `[-1.0, 1.0]`). Интерфейс
передачи данных описан в `AudioInput.stream`: он ожидает callable без аргументов,
возвращающий итерируемую последовательность сэмплов. Теперь вместо самостоятельной
реализации генератора можно воспользоваться `AudioInput.microphone_generator`,
который использует `sounddevice` и `numpy` для захвата и нормализации данных.

Минимальные шаги для запуска с микрофоном теперь сводятся к установке зависимостей
`sounddevice` и `numpy`, после чего достаточно вызвать CLI с параметром
`--input microphone`. При необходимости можно ограничить длительность захвата
через `--seconds` (значение `0` оставляет режим непрерывным), а также указать
конкретные устройства по идентификатору.

Если нужно встроить микрофонный поток в отдельный скрипт, можно обратиться к
новому генератору напрямую:

```python
from rg_interp.audio_input import AudioInput
from rg_interp.config import AppConfig
from rg_interp.logging_utils import setup_logging
from rg_interp.ui.cli import create_pipeline

config = AppConfig.load()
setup_logging()

chunk_size = int(config.audio.sample_rate * config.audio.chunk_duration)
microphone = AudioInput.microphone_generator(
    sample_rate=config.audio.sample_rate,
    chunk_size=chunk_size,
    channels=config.audio.channels,
)
pipeline = create_pipeline(config, enable_playback=True)

async def run():
    await pipeline.run(microphone, config.audio.sample_rate, "ru", "en")
```

## Про воспроизведение

Модуль `AudioOutput` научился воспроизводить звук через `sounddevice`, если
передать при создании `AudioOutput(realtime_playback=True)`. В CLI это управляется
флагом `--no-playback`: по умолчанию синтезированная речь звучит в режиме реального
времени, но при необходимости вывод можно отключить.

## Итог

Запуск «вживую» теперь доступен прямо из CLI. Проект комплектуется генератором
для микрофона и поддержкой вывода через `sounddevice`, поэтому после установки
зависимостей достаточно выполнить `python -m rg_interp.ui.cli --input microphone`
и при необходимости указать нужные устройства захвата/проигрывания.
