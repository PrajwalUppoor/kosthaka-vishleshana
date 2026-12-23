"""Reads the hand-written BPHS_*.md reports: a source for importing people and for regression tests."""
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .constants import NINE, SIGNS

_MONTHS = {m: i + 1 for i, m in enumerate(
    "january february march april may june july august september october november december".split())}


@dataclass
class ReportRow:
    sign: int
    degree: float
    house: int
    vargas: dict[str, int]  # "D9" and whichever other charts the report tabulates


@dataclass
class Report:
    path: Path
    gender: str
    local: datetime
    lat: float
    lon: float
    tz_offset: float
    place: str
    place_note: str  # set when the report only assumes the place
    rows: dict[str, ReportRow]
    sav: dict[int, int] = field(default_factory=dict)
    dasha: dict[str, tuple[str, str]] = field(default_factory=dict)


def _sign(text: str) -> int:
    return next(i for i, name in enumerate(SIGNS) if name in text)


def _cells(line: str) -> list[str]:
    return [c.strip(" *") for c in line.strip().strip("|").split(" | ")]


def _row(cells: list[str], header: list[str]) -> ReportRow:
    d, m, s = re.search(r"(\d+)°(\d+)'([\d.]+)\"", cells[1]).groups()
    vargas = {}
    for title, cell in zip(header, cells):
        code = re.match(r"D\d+", title)
        if code and code[0] != "D1" and any(name in cell for name in SIGNS):  # a "derivation" column has no sign
            vargas[code[0]] = _sign(cell)
    return ReportRow(_sign(cells[1]), int(d) + int(m) / 60 + float(s) / 3600,
                     int(re.search(r"H(\d+)", cells[2]).group(1)), vargas)


def _place(text: str, subject: str, path: Path) -> tuple[str, str]:
    """The birth place as the report names it, and a note if the report only assumed it."""
    if named := re.search(r"\*\*, ([^(`*]+?) \(`[\d.]+° N", subject):
        return named[1], ""
    if assumed := re.search(r"Default (\w+) coordinates", text):
        return assumed[1], f"The report gives no birth city and assumes {assumed[1]}. "
    raise ValueError(f"{path.name} does not name a birth place")


def parse_report(path: Path) -> Report:
    text = path.read_text(encoding="utf-8")
    subject = next(line for line in text.splitlines() if line.startswith("**Subject:**"))
    day, month, year = re.search(r"(\d{1,2}) ([A-Z][a-z]+) (\d{4})", subject).groups()
    clock = re.search(r"(\d{2}):(\d{2}):(\d{2})(?: (AM|PM))?", subject)
    hour = int(clock[1]) + (12 if clock[4] == "PM" and int(clock[1]) < 12 else 0)
    if not re.search(r"\bIST\b", subject):
        raise ValueError(f"{path.name} is not in Indian Standard Time, the only zone these reports use")
    lat, lon = map(float, re.search(r"([\d.]+)° N, ([\d.]+)° E", text).groups())

    header = _cells(next(line for line in text.splitlines() if line.startswith("| Body |")))
    rows: dict[str, ReportRow] = {}
    for line in text.splitlines():
        match = re.match(r"\| \*\*(Lagna|" + "|".join(NINE) + r")(?: \(Mean\))?\*\* \|", line)
        if match and match[1] not in rows and "°" in line:
            rows[match[1]] = _row(_cells(line), header)

    sav: dict[int, int] = {}
    for line in text.splitlines():
        match = re.match(r"\| \*\*H(\d+)\*\* \|(.+)", line)
        if match:
            cells = [c.strip(" *") for c in match[2].split("|")]
            if len(cells) > 8 and cells[8].isdigit():
                sav[int(match[1])] = int(cells[8])
    if not sav:
        lines = text.splitlines()
        at = next(i for i, line in enumerate(lines) if re.match(r"\| \*?\*?H1 ", line))
        sav = {i + 1: int(v) for i, v in enumerate(re.findall(r"\d+", lines[at + 2]))}

    dasha = {}
    for lord, start, end in re.findall(
            r"(" + "|".join(NINE) + r") MD\b[^\n]*?`(\d{4}-\d\d-\d\d)`?[ *]*→[ *]*`?(\d{4}-\d\d-\d\d)", text):
        dasha.setdefault(lord, (start, end))
    return Report(path, "Female" if "Female" in subject else "Male",
                  datetime(int(year), _MONTHS[month.lower()], int(day), hour, int(clock[2]), int(clock[3])),
                  lat, lon, 5.5, *_place(text, subject, path), rows, sav, dasha)


def find_reports(folder: Path) -> list[Path]:
    return sorted(folder.glob("BPHS_*Analysis.md"))
