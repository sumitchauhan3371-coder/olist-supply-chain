"""Read the bundled study offline and regenerate its CSV exports on demand."""
import csv
from contextlib import closing
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATABASE = (DATA / "relay.sqlite").as_uri() + "?mode=ro"


STUDY_TABLES = ("demand", "models", "destinations", "risk_deciles", "inventory")
EXPORTS = STUDY_TABLES + ("merchants", "lanes", "weekly_forecast")


def records(name):
    if name not in EXPORTS:
        raise ValueError("Unknown study table")
    with closing(sqlite3.connect(DATABASE, uri=True)) as db:
        db.row_factory = sqlite3.Row
        rows = [dict(row) for row in db.execute("SELECT * FROM " + name)]
    if name == "models":
        for row in rows:
            row["selected"] = bool(row["selected"])
    return rows


def load():
    study = json.loads((DATA / "study.json").read_text(encoding="utf8"))
    study.update({name: records(name) for name in STUDY_TABLES})
    return study


def tables():
    for name in EXPORTS:
        yield name, records(name)


def export(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, rows in tables():
        with (folder / f"{name}.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    export(ROOT / "exports")
