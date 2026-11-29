"""Grid penalties for the live after-qualifying prediction (Phase 18).

Historical rows already use the real starting grid (f1db/Jolpica GridPosition, after
penalties), but a live 'quali' prediction is made before the official grid exists. This
module turns the qualifying order into the expected starting grid:

Sources (manual wins over automatic for the same car):
1. data/grid_penalties.csv: year,round,driver,kind,value,source,note
   driver = car number or 3-letter code; kind = places | back | pit_lane | grid
   ('grid' = the official starting slot, value = slot). '#' lines are comments.
2. OpenF1 race control: 'FIA STEWARDS: ...' messages of this meeting's FINISHED sessions,
   and messages of the previous race that say a penalty applies at the NEXT event.
   Investigations, reprimands, time penalties and deleted laps are not grid penalties.

Order (an approximation of the FIA Sporting Regulations; give 'grid' rows when the
official grid is out):
- 'grid' rows take their stated slot;
- grid-place penalties of a car add up; a car moves back by that many places, behind the
  car that ends up in its target slot; penalised cars are processed in qualifying order;
- a car whose penalty runs past the end of the field, or with a back-of-grid penalty,
  starts behind every other car (several: in qualifying order);
- pit-lane starters have no slot (GridPosition None -> pit_lane_start = 1 in the rows).
"""
from __future__ import annotations

import csv
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

KINDS = ("places", "back", "pit_lane", "grid")
MANUAL_PATH = Path("data/grid_penalties.csv")
MANUAL_HEADER = "year,round,driver,kind,value,source,note"

_STEWARDS = re.compile(r"^\s*FIA STEWARDS", re.IGNORECASE)
_CAR = re.compile(r"CARS?\s+(\d{1,2})\b", re.IGNORECASE)
_SEVERAL = re.compile(r"\bCARS\b|\bCAR\s+\d{1,2}\b.*\bCAR\s+\d{1,2}\b", re.IGNORECASE)
_PLACES = re.compile(r"(\d{1,2})\s*-?\s*PLACES?\s+GRID\s+(?:PLACE\s+)?PENALTY", re.IGNORECASE)
_BACK = re.compile(r"BACK\s+OF\s+THE\s+(?:STARTING\s+)?GRID", re.IGNORECASE)
_PIT = re.compile(r"(START|STARTS|STARTING)\s+FROM\s+THE\s+PIT\s*-?\s*LANE|PIT\s*-?\s*LANE\s+START",
                  re.IGNORECASE)
_NOT_YET = re.compile(r"UNDER INVESTIGATION|WILL BE INVESTIGATED|NOTED|NO FURTHER|REPRIMAND|"
                      r"DELETED|TIME PENALTY|SECOND PENALTY|STOP AND GO|DRIVE THROUGH",
                      re.IGNORECASE)
_NEXT = re.compile(r"NEXT\s+(RACE|EVENT|COMPETITION|GRAND\s+PRIX)", re.IGNORECASE)


@dataclass(frozen=True)
class Penalty:
    """One grid penalty for one car."""

    number: int | None      # car number (None: matched by code)
    code: str | None        # 3-letter driver code
    kind: str               # places | back | pit_lane | grid
    value: int = 0          # places, or the slot for 'grid'
    source: str = ""
    text: str = ""

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ValueError(f"Unknown penalty kind {self.kind!r}. Use one of {KINDS}.")
        if self.kind in ("places", "grid") and self.value <= 0:
            raise ValueError(f"A {self.kind!r} penalty needs a positive value.")


# ---------- reading ----------
def parse_race_control(messages: Iterable[dict[str, Any]], next_event: bool = False,
                       source: str = "OpenF1 race control") -> list[Penalty]:
    """Grid penalties in stewards' messages. next_event=True: only those that say they
    apply at the NEXT event (the previous race's messages); False: only the others."""
    out = []
    for msg in messages:
        text = str(msg.get("Message") or "")
        if not _STEWARDS.search(text) or _NOT_YET.search(text):
            continue
        if bool(_NEXT.search(text)) != next_event:
            continue
        cars = [int(c) for c in _CAR.findall(text)]
        if len(cars) != 1 or _SEVERAL.search(text):   # ambiguous: never guess
            continue
        places = _PLACES.search(text)
        if places:
            out.append(Penalty(cars[0], None, "places", int(places.group(1)), source, text))
        elif _BACK.search(text):
            out.append(Penalty(cars[0], None, "back", 0, source, text))
        elif _PIT.search(text):
            out.append(Penalty(cars[0], None, "pit_lane", 0, source, text))
    return out


def load_manual(year: int, rnd: int, path: Path | str = MANUAL_PATH) -> list[Penalty]:
    """Rows of data/grid_penalties.csv for one race (missing file: none)."""
    target = Path(path)
    if not target.exists():
        return []
    lines = [ln for ln in target.read_text(encoding="utf-8").splitlines()
             if ln.strip() and not ln.lstrip().startswith("#")]
    out = []
    for row in csv.DictReader(lines):
        if int(row["year"]) != year or int(row["round"]) != rnd:
            continue
        driver = row["driver"].strip()
        number = int(driver) if driver.isdigit() else None
        code = None if number is not None else driver.upper()
        value = int(row.get("value") or 0)
        out.append(Penalty(number, code, row["kind"].strip(), value,
                           row.get("source", "").strip() or "manual",
                           row.get("note", "").strip()))
    return out


def merge(manual: Sequence[Penalty], automatic: Sequence[Penalty],
          codes: dict[int, str] | None = None) -> list[Penalty]:
    """Manual rows replace every automatic row of the same car."""
    codes = codes or {}

    def key(p: Penalty) -> str:
        if p.number is not None:
            return codes.get(p.number, str(p.number)).upper()
        return (p.code or "").upper()

    overridden = {key(p) for p in manual}
    return list(manual) + [p for p in automatic if key(p) not in overridden]


# ---------- applying ----------
@dataclass(frozen=True)
class GridResult:
    """Starting slot per car (None = pit lane) and a line per applied penalty."""

    slots: dict[int, int | None]
    applied: list[str]
    unmatched: list[Penalty]


def apply_penalties(order: Sequence[int], penalties: Sequence[Penalty],
                    codes: dict[int, str] | None = None) -> GridResult:
    """order: car numbers in qualifying order (P1 first). See the module docstring."""
    codes = codes or {}
    by_code = {c.upper(): n for n, c in codes.items()}
    qpos = {car: i + 1 for i, car in enumerate(order)}
    places: dict[int, int] = {}
    fixed: dict[int, int] = {}
    back: set[int] = set()
    pit: set[int] = set()
    applied, unmatched = [], []
    for p in penalties:
        car = p.number if p.number is not None else by_code.get((p.code or "").upper())
        if car is None or car not in qpos:
            unmatched.append(p)
            continue
        label = f"car {car}{' (' + codes[car] + ')' if car in codes else ''}"
        if p.kind == "places":
            places[car] = places.get(car, 0) + p.value
            applied.append(f"{label}: {p.value}-place grid penalty ({p.source})")
        elif p.kind == "back":
            back.add(car)
            applied.append(f"{label}: back of the grid ({p.source})")
        elif p.kind == "pit_lane":
            pit.add(car)
            applied.append(f"{label}: pit-lane start ({p.source})")
        else:
            fixed[car] = p.value
            applied.append(f"{label}: official grid slot {p.value} ({p.source})")
    racing = [c for c in order if c not in pit]
    free = [c for c in racing if c not in fixed]
    n_slots = len(racing)
    front, rear = [], []
    for car in free:
        moved = qpos[car] + places.get(car, 0)
        if car in back or (car in places and moved > n_slots):
            rear.append(car)
        else:
            front.append((moved + (0.5 if car in places else 0.0), qpos[car], car))
    ordered = [c for _, _, c in sorted(front)] + sorted(rear, key=lambda c: qpos[c])
    slots: dict[int, int | None] = {c: None for c in pit}
    taken = set(fixed.values())
    open_slots = [s for s in range(1, n_slots + 1) if s not in taken]
    slots.update(fixed)
    slots.update(zip(ordered, open_slots))
    return GridResult(slots, applied, unmatched)
