from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.conftest import jpeg
from tools import fetch_images


@pytest.fixture
def manifest(tmp_path: Path) -> Path:
    item = {"label": {"none": ["1r"]}, "items": [{"items": [{"body": {"id": "https://example.org/1"}}]}]}
    p = tmp_path / "m.json"
    p.write_text(json.dumps({"items": [item]}), encoding="utf-8")
    return p


def test_only_a_whole_jpeg_is_kept(manifest: Path, tmp_path: Path) -> None:
    out = tmp_path / "out"
    assert fetch_images.fetch_all(manifest, out, get=lambda _: b"<html>error</html>", pause=0) == ["1r"]
    assert list(out.iterdir()) == []
    for bad in (b"\xff\xd8\xff", b"\xff\xd8\xffdata", jpeg("")[:400]):
        assert fetch_images.fetch_all(manifest, out, get=lambda _, bad=bad: bad, pause=0) == ["1r"]
        assert list(out.iterdir()) == []
    assert fetch_images.fetch_all(manifest, out, get=lambda _: jpeg("data"), pause=0) == []
    assert [p.name for p in out.iterdir()] == ["002_1r.jpg"]


def test_present_photo_is_skipped_and_a_broken_one_is_fetched_again(manifest: Path, tmp_path: Path) -> None:
    out = tmp_path / "out"
    out.mkdir()
    new = jpeg("new")
    (out / "002_1r.jpg").write_bytes(jpeg("")[:400])
    fetch_images.fetch_all(manifest, out, get=lambda _: new, pause=0)
    fetch_images.fetch_all(manifest, out, get=lambda _: jpeg("other"), pause=0)
    assert (out / "002_1r.jpg").read_bytes() == new
