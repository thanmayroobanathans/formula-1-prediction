"""Business edition: licence-clean 'quali' predictions from a licensed weekend feed."""
import json

import pytest

from pitwall.errors import PitwallError
from pitwall.predict.fan_export import licence_block
from pitwall.sources.licensed_weekend import (
    SOURCE_ID, LicensedWeekendResults, WeekendLicenceError,
)

pytest.importorskip("pitwall_ingest")


class FakeF1db:
    """Two drivers raced round 1; round 2 has no qualifying in f1db yet."""

    def get_schedule(self, year):
        return [{"Round": 1, "EventName": "A"}, {"Round": 2, "EventName": "B"}]

    def get_results(self, year, rnd):
        if rnd != 1:
            return []
        return [{"DriverId": "lando-norris", "Driver": "NOR", "FullName": "Lando Norris",
                 "TeamId": "mclaren", "Team": "McLaren", "Number": 4.0},
                {"DriverId": "max-verstappen", "Driver": "VER", "FullName": "Max Verstappen",
                 "TeamId": "red-bull", "Team": "Red Bull", "Number": 1.0}]

    def get_qualifying(self, year, rnd):
        return [{"DriverId": "lando-norris", "Position": 1.0}] if rnd == 1 else []

    def get_pitstops(self, year, rnd):
        return ["delegated"]


COMMERCIAL = {"source_name": "Acme Timing", "license_type": "proprietary-commercial",
              "commercial_allowed": True, "agreement_ref": "ACME-2026-7",
              "attribution_text": "Timing © Acme, used under licence."}


def folder(tmp_path, tag=COMMERCIAL, rows="position,driver,q1,q2,q3\n1,VER,1:23.1,1:22.9,1:22.5\n"
           "2,lando-norris,1:23.3,1:23.0,1:22.6\n"):
    d = tmp_path / "weekend"
    d.mkdir(parents=True)
    if tag is not None:
        (d / "license.json").write_text(json.dumps(tag))
    (d / "2026-r02-qualifying.csv").write_text(rows)
    return d


def test_fills_the_missing_grid_from_the_licensed_feed(tmp_path):
    src = LicensedWeekendResults(FakeF1db(), folder(tmp_path))
    q = src.get_qualifying(2026, 2)
    assert [r["DriverId"] for r in q] == ["max-verstappen", "lando-norris"]
    assert q[0]["TeamId"] == "red-bull" and q[0]["Q3Seconds"] == pytest.approx(82.5)
    assert src.sources_used() == ["f1db", SOURCE_ID]
    assert src.licence_tags()[SOURCE_ID]["agreement_ref"] == "ACME-2026-7"


def test_f1db_wins_when_it_has_the_data(tmp_path):
    src = LicensedWeekendResults(FakeF1db(), folder(tmp_path))
    assert src.get_qualifying(2026, 1) == [{"DriverId": "lando-norris", "Position": 1.0}]
    assert src.sources_used() == ["f1db"] and src.licence_tags() == {}
    assert src.get_pitstops(2026, 1) == ["delegated"]  # everything else is f1db


def test_noncommercial_feed_is_refused_in_clean_mode(tmp_path):
    nc = {**COMMERCIAL, "license_type": "CC-BY-NC-4.0", "commercial_allowed": False}
    with pytest.raises(WeekendLicenceError):
        LicensedWeekendResults(FakeF1db(), folder(tmp_path, nc)).get_qualifying(2026, 2)


def test_feed_without_licence_or_with_a_false_claim_is_refused(tmp_path):
    with pytest.raises(WeekendLicenceError):
        LicensedWeekendResults(FakeF1db(), folder(tmp_path, None)).get_qualifying(2026, 2)
    lie = {**COMMERCIAL, "license_type": "CC-BY-NC-SA-4.0"}  # NC licence claiming commercial
    from pitwall_ingest.licensing import LicenseConsistencyError
    with pytest.raises(LicenseConsistencyError):
        LicensedWeekendResults(FakeF1db(), folder(tmp_path / "x", lie)).get_qualifying(2026, 2)


def test_bad_rows_are_rejected(tmp_path):
    with pytest.raises(PitwallError, match="unknown driver"):
        LicensedWeekendResults(FakeF1db(), folder(tmp_path, rows="position,driver\n1,ZZZ\n")
                               ).get_qualifying(2026, 2)
    with pytest.raises(PitwallError, match="positions"):
        LicensedWeekendResults(FakeF1db(), folder(tmp_path / "b", rows="position,driver\n1,VER\n3,NOR\n")
                               ).get_qualifying(2026, 2)


def test_record_licence_block_uses_the_feed_tag():
    rec = {"licence_mode": "clean", "sources": ["f1db", SOURCE_ID],
           "licence_tags": {SOURCE_ID: COMMERCIAL}}
    block = licence_block(rec)
    assert block["commercial_ok"] and [s["name"] for s in block["sources"]] == ["f1db", "Acme Timing"]
    untagged = {"licence_mode": "clean", "sources": ["f1db", SOURCE_ID]}
    assert not licence_block(untagged)["commercial_ok"]


def test_jolpica_is_not_commercial():
    rec = {"availability": {}}  # a non-clean record: f1db + Jolpica
    assert not licence_block(rec)["commercial_ok"]
