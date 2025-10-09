from pathlib import Path

from rg_interp.scripts.download_models import ModelResource, _open_resource_stream


def test_open_resource_stream_package_scheme_reads_utf8_text():
    resource = ModelResource(
        name="asr-sample",
        url="package://rg_interp.scripts.default_models/asr/sample_text.txt",
        relative_path=Path("dummy"),
    )

    with _open_resource_stream(resource) as stream:
        content = stream.read().decode("utf-8")

    assert "пример" in content
    assert "моделей" in content
