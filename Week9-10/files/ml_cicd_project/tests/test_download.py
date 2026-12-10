from io import BytesIO

import pytest

from src import download


def test_download_local_model(tmp_path):
    source = tmp_path / "model.joblib"
    source.write_bytes(b"model data")

    destination = tmp_path / "downloads"

    result = download.download_model(str(source), str(destination))

    assert result.exists()
    assert result.read_bytes() == b"model data"


def test_download_from_url(tmp_path, monkeypatch):
    monkeypatch.setattr(
        download,
        "urlopen",
        lambda source, timeout: BytesIO(b"model data"),
    )

    result = download.download_model(
        "https://example.com/model.joblib",
        str(tmp_path),
    )

    assert result.name == "model.joblib"
    assert result.read_bytes() == b"model data"


def test_download_url_without_filename(tmp_path, monkeypatch):
    monkeypatch.setattr(
        download,
        "urlopen",
        lambda source, timeout: BytesIO(b"model data"),
    )

    result = download.download_model(
        "https://example.com/",
        str(tmp_path),
    )

    assert result.name == "model.joblib"


def test_missing_local_model(tmp_path):
    with pytest.raises(FileNotFoundError):
        download.download_model(
            str(tmp_path / "missing.joblib"),
            str(tmp_path / "downloads"),
        )


def test_main(tmp_path, monkeypatch, capsys):
    source = tmp_path / "model.joblib"
    source.write_bytes(b"model data")

    destination = tmp_path / "downloads"

    monkeypatch.setattr(
        "sys.argv",
        [
            "download.py",
            "--source",
            str(source),
            "--destination",
            str(destination),
        ],
    )

    download.main()

    assert "Model downloaded successfully" in capsys.readouterr().out
