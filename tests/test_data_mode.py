"""DATA_MODE: open uses every registered source; commercial only commercial=true ones."""
import json

import pytest

from pitwall.data_mode import REGISTRY, LicenceError, check_sources, data_mode, registry

FIELDS = {"id", "kind", "name", "url", "licence", "licenceUrl", "attribution", "commercial",
          "usedBy"}


def test_default_mode_is_open(monkeypatch):
    monkeypatch.delenv("DATA_MODE", raising=False)
    assert data_mode() == "open"
    monkeypatch.setenv("DATA_MODE", "bogus")
    with pytest.raises(ValueError):
        data_mode()


def test_every_entry_has_the_required_fields():
    entries = json.loads(REGISTRY.read_text())["entries"]
    assert len({e["id"] for e in entries}) == len(entries)
    for entry in entries:
        assert FIELDS <= set(entry), entry["id"]
        assert isinstance(entry["commercial"], bool)
        assert entry["url"].startswith("https://")


def test_open_allows_non_commercial_and_commercial_refuses_it():
    check_sources(["f1db", "jolpica", "openf1", "open-meteo"], mode="open")
    check_sources(["f1db"], mode="commercial")
    with pytest.raises(LicenceError, match="jolpica"):
        check_sources(["f1db", "jolpica"], mode="commercial")
    with pytest.raises(LicenceError, match="registry"):
        check_sources(["mystery-feed"], mode="open")


def test_commercial_mode_forces_licence_clean_sources(monkeypatch):
    from pitwall.predict.service import default_sources
    monkeypatch.setenv("DATA_MODE", "commercial")
    sources = default_sources()
    assert sources.clean and sources.weekend is None and sources.weather is None
    assert registry()["f1db"]["commercial"] is True
