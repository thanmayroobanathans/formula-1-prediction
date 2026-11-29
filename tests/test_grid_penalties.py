"""Phase 18: grid penalties for the live after-qualifying prediction. Offline."""
import pytest

from pitwall.predict.grid_penalties import (
    Penalty, apply_penalties, load_manual, merge, parse_race_control,
)

ORDER = [63, 12, 4, 81, 6, 1, 16, 44]          # qualifying order, P1 first
CODES = {63: "RUS", 12: "ANT", 4: "NOR", 81: "PIA", 6: "HAD", 1: "VER", 16: "LEC", 44: "HAM"}


def _grid(result):
    return [car for car, slot in sorted(((c, s) for c, s in result.slots.items()
                                         if s is not None), key=lambda x: x[1])]


def test_no_penalty_keeps_the_qualifying_order():
    result = apply_penalties(ORDER, [])
    assert _grid(result) == ORDER and result.applied == []


def test_places_penalty_moves_the_car_back_behind_the_target_slot():
    result = apply_penalties(ORDER, [Penalty(63, None, "places", 3)], CODES)
    assert _grid(result) == [12, 4, 81, 63, 6, 1, 16, 44]
    assert "RUS" in result.applied[0]


def test_penalties_add_up_and_run_past_the_end_to_the_back():
    pens = [Penalty(12, None, "places", 5), Penalty(12, None, "places", 5)]
    assert _grid(apply_penalties(ORDER, pens))[-1] == 12


def test_back_of_grid_and_pit_lane():
    pens = [Penalty(None, "NOR", "back"), Penalty(81, None, "pit_lane"),
            Penalty(16, None, "back")]
    result = apply_penalties(ORDER, pens, CODES)
    assert result.slots[81] is None                     # pit lane: no slot
    grid = _grid(result)
    assert grid[-2:] == [4, 16]                         # back markers in qualifying order
    assert len(grid) == 7 and sorted(result.slots.values(), key=lambda s: s or 0)[1:] == \
        list(range(1, 8))


def test_official_grid_slot_is_respected():
    result = apply_penalties(ORDER, [Penalty(1, None, "grid", 2)], CODES)
    assert result.slots[1] == 2 and result.slots[63] == 1 and result.slots[12] == 3


def test_unknown_car_is_reported_not_applied():
    result = apply_penalties(ORDER, [Penalty(99, None, "places", 3)])
    assert _grid(result) == ORDER and len(result.unmatched) == 1


def test_bad_penalties_are_refused():
    with pytest.raises(ValueError):
        Penalty(1, None, "places", 0)
    with pytest.raises(ValueError):
        Penalty(1, None, "drive_through", 0)


MESSAGES = [
    {"Message": "FIA STEWARDS: 3 PLACE GRID PENALTY FOR CAR 63 (RUS) - IMPEDING"},
    {"Message": "FIA STEWARDS: CAR 44 (HAM) REQUIRED TO START FROM THE BACK OF THE GRID"},
    {"Message": "FIA STEWARDS: CAR 16 (LEC) WILL START FROM THE PIT LANE"},
    {"Message": "FIA STEWARDS: CAR 1 (VER) UNDER INVESTIGATION - IMPEDING"},
    {"Message": "FIA STEWARDS: 5 SECOND TIME PENALTY FOR CAR 4 (NOR)"},
    {"Message": "FIA STEWARDS: REPRIMAND FOR CAR 81 (PIA)"},
    {"Message": "FIA STEWARDS: CARS 1 AND 4 - 3 PLACE GRID PENALTY"},
    {"Message": "CAR 6 (HAD) TIME 1:23.456 DELETED - TRACK LIMITS AT TURN 4"},
    {"Message": "FIA STEWARDS: 5 PLACE GRID PENALTY FOR CAR 12 (ANT) AT THE NEXT RACE"},
]


def test_race_control_parsing_keeps_only_real_grid_penalties():
    found = {(p.number, p.kind, p.value) for p in parse_race_control(MESSAGES)}
    assert found == {(63, "places", 3), (44, "back", 0), (16, "pit_lane", 0)}


def test_next_event_penalties_come_only_from_the_previous_race():
    carried = parse_race_control(MESSAGES, next_event=True)
    assert [(p.number, p.value) for p in carried] == [(12, 5)]


def test_manual_rows_replace_automatic_ones_for_the_same_car(tmp_path):
    path = tmp_path / "grid_penalties.csv"
    path.write_text("# comment\nyear,round,driver,kind,value,source,note\n"
                    "2026,23,RUS,places,5,FIA doc 12,gearbox\n"
                    "2026,22,VER,back,,FIA doc 3,\n", encoding="utf-8")
    manual = load_manual(2026, 23, path)
    assert [(p.code, p.kind, p.value) for p in manual] == [("RUS", "places", 5)]
    merged = merge(manual, parse_race_control(MESSAGES), CODES)
    russell = [p for p in merged if p.code == "RUS" or p.number == 63]
    assert len(russell) == 1 and russell[0].value == 5
    assert load_manual(2026, 23, tmp_path / "missing.csv") == []
