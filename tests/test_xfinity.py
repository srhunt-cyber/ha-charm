"""Native Xfinity provider contract."""
import importlib
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
import pytest

package = ModuleType("charm_xfinity_test")
package.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components" / "charm")]
sys.modules[package.__name__] = package
xf = importlib.import_module(package.__name__ + ".xfinity")
fav = importlib.import_module(package.__name__ + ".favorites")
alexa = importlib.import_module(package.__name__ + ".alexa_catalog")


def test_verified_links():
    row = {"name": "ESPN", "callsign": "ESPND", "company_id": "7642769970651506105", "station_id": "7606236790691034117"}
    assert xf.xfinity_url(row, apple=True) == "xtv://watch/7642769970651506105/7606236790691034117?client=tvOS"
    assert xf.xfinity_url(row, apple=False) == "xtv://live/ESPN/7642769970651506105/ESPND"
    assert "--activity-clear-top" in xf.xfinity_adb_command(row)
    assert xf.ACTIVITY in xf.xfinity_adb_command(row)
    for invalid in ("1; reboot", 7606236790691034117, "", "1/2"):
        with pytest.raises(ValueError):
            xf.xfinity_url({**row, "station_id": invalid}, apple=True)
    with pytest.raises(ValueError):
        xf.xfinity_adb_command({**row, "callsign": "ESPN; reboot"})


def test_import():
    company = "7642769970651506105"
    base = {"companyId": company, "entitled": True, "isHD": True}
    data = {"_embedded": {"channels": [
        {**base, "callSign": "ESPND", "stationId": "7562343238554664117", "number": 1205, "secret": "never"},
        {**base, "callSign": "ES2HD", "stationId": "1234567890123456789", "number": 1206},
        {**base, "callSign": "ESPND", "stationId": "7562343238554664117", "number": 11205, "isTve": True},
        {**base, "callSign": "ESPN", "stationId": "7606236790691034117", "isHD": False, "_links": {"associatedHD": {"href": "#tag:channel-station:7562343238554664117:chNum:1205"}}},
        {**base, "callSign": "X", "stationId": "999", "entitled": False},
    ]}}
    result = xf.import_catalog(data)
    assert len(result) == 2
    assert result[0]["number"] == "1205"
    assert "secret" not in result[0]
    assert xf.catalog_for_settings({}) == []
    catalog = xf.catalog_for_settings({"xfinity_enabled": True, "xfinity_catalog": result})
    assert any(r["number"] == "xfinity:" + company + ":7562343238554664117" for r in catalog)


def test_favorites_voice():
    key = "xfinity:7642769970651506105:7562343238554664117"
    rows = fav.parse_favorites("ESPN|9068\nESPN|" + key)
    assert fav.voice_label(rows[1]) == "ESPN Xfinity"
    intents, conflicts = alexa.build_voice_catalog({"bar": SimpleNamespace(favorites=rows)})
    assert not conflicts
    assert any(i.name == "CHaRM Watch ESPN Xfinity" and i.room_channels == (("bar", key),) for i in intents)
    with pytest.raises(ValueError):
        fav.parse_favorites("bad|xfinity:1:2; reboot")
