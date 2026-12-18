"""Exercise the real packet, crop and control generators with synthetic pages."""

from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw

from routes.v import packets, pictures, scoring, stats
from routes.v.design import Site


def test_blind(tmp_path: Path) -> None:
    import random
    from dataclasses import asdict

    page = Image.new("RGB", (100, 200))
    site = asdict(Site("Z9", "f8r", 1, 2, "choykal", 3, ("y", "k")))
    call = packets.location_call(tmp_path, random.Random(1), ["ABC"], {"ABC": site}, {"ABC": page})
    assert all(s not in packets.prompt(call) for s in ("f8r", "choykal", "secret", "Z9"))
    assert all(p.suffix == ".png" and not Image.open(p).getexif() for p in (tmp_path / call["run"]).iterdir())


def test_foil_triplet() -> None:
    rows = {}
    controls = []
    for i in range(60):
        small, large = f"a{i}", f"b{i}"
        controls.append([small, large, 0.25, 1.25])
        for k, right in ((small, 106), (large, 126)):
            rows[k] = dict(unclear=False, left=100, right=right, height=20, join=False, recognised=False)
    assert scoring.control(2, controls, rows)["pass"]
    for i in range(9):
        rows[f"a{i}"]["unclear"] = True
    assert not scoring.control(2, controls, rows)["pass"]


def test_leak_and_wrong_location() -> None:
    a = Image.new("L", pictures.SIZE, 255)
    b = a.copy()
    ImageDraw.Draw(b).rectangle((10, 10, 20, 20), fill=0)
    assert not scoring.leak([["a", "b"]] * 25, {"a": a, "b": b})["pass"]
    assert scoring.agree([[1, 1, 4, 4]] * 2, [[1, 1, 4, 4]] * 2)
    assert not scoring.agree([[1, 1, 4, 4]] * 2, [[1, 8, 4, 11]] * 2)
    assert not scoring.agree(None, None)


def test_repeated_keys_stay_apart(tmp_path: Path) -> None:
    import random

    images = {str(i): Image.new("L", (20, 20)) for i in range(60)}
    families = [[str(i), str(i + 30)] for i in range(30)]
    calls = packets.deal(tmp_path, random.Random(12), images, families)
    assert max(len(c["images"]) for c in calls) <= packets.GRADE_LOAD
    assert Counter(Path(n).stem for c in calls for n in c["images"]) == Counter(images.keys())
    assert all(not set(g) <= {Path(n).stem for n in c["images"]} for g in families for c in calls)
    assert stats.tail([1] * 10, True) == 2 / 1024


def test_no_assembly_rectangle() -> None:
    page = Image.new("L", (500, 200), 209)
    pen = ImageDraw.Draw(page)
    for x in (200, 242):
        pen.rectangle((x, 80, x + 29, 103), fill=43)
    frame = pictures.render(page, [[4000, 4000, 4600, 5200], [4840, 4000, 5440, 5200]], 24, 72)
    assert frame is not None and frame.getpixel((600, 380)) == 255


def test_context_order_and_recognition() -> None:
    groups = [[f"h{i}", f"l{i}"] for i in range(150)]
    controls = [[f"a{i}", f"b{i}", 0.25, 0.75 if i < 60 else 0.50] for i in range(64)]
    sheet = {k: str(i % 25) for i, g in enumerate(groups) for k in g}
    known = {k: k == "h0" for k in sheet}
    plan = dict(test=3, groups=groups, copies={}, sheet=sheet, known=known, controls=controls)
    rows = {}
    for a, b, *_ in groups + [pair[:2] for pair in controls]:
        for k in (str(a), str(b)):
            right = 116 if k[0] in "hb" else 106
            rows[k] = dict(unclear=False, left=100, right=right, height=20, join=False, recognised=False)
    result = scoring.evaluate(plan, rows)
    assert result["status"] == "found" and result["unrecognised_n"] == 149
    for a, b in groups:
        rows[a]["right"], rows[b]["right"] = 106, 116
    result = scoring.evaluate(plan, rows)
    assert result["status"] == "not found" and result["statistic"] == 0 and result["p"] == 1
