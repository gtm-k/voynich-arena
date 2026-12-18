"""The stored replies of the calls of one route, for the checks of the report.

A record gives the model, the question and the reply. It does not show which pictures a call of Astra got: the names and
hashes of its inputs are taken as stored.
"""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from typing import Any

from arena.models import check_reply, usable

Row = dict[str, Any]


def digest(text: str) -> str:
    return sha256(text.encode()).hexdigest()


class Calls:
    """The calls of a route that give evidence. "lost" collects the ones that were asked for here and give none."""

    def __init__(self, folder: Path, rows: list[Row]) -> None:
        self.folder, self.lost = folder, set[str]()
        self.files = {p.name for p in folder.glob("*.reply.txt") if p.is_file()}
        self.good: dict[str, Row] = {}
        for row in rows:
            if usable(row):
                self.good.setdefault(row["run_id"], row)

    def reply(self, run: str, role: str, brief: str, schema: Row, by: str = "", not_by: str = "") -> Row | None:
        """The reply to the question with the hash "brief". "by": the model that had to answer. "not_by": the model
        whose work was judged, so it may not be the judge."""
        data, row = None, self.good.get(run)
        fits = row and (row["role"], row["brief_sha256"]) == (role, brief) and row["model"] in (by or row["model"],)
        # The name of the file says whose reply it is. A record can come from a stranger, so it may name no other file.
        own = row and row["reply"] == f"{run}.{role}.{row['attempt']}.reply.txt" and row["reply"] in self.files
        if row and fits and row["model"] != not_by and own:
            raw = (self.folder / row["reply"]).read_bytes()
            if sha256(raw).hexdigest() == row["reply_sha256"]:
                data = check_reply(raw.decode("utf-8"), schema)[0]
        if data is None:
            self.lost.add(run)
        return data
