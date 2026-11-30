"""Native DIRECTV provider contract and backward compatibility."""
import importlib
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

package = ModuleType("charm_directv_test")
package.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components" / "charm")]
sys.modules[package.__name__] = package
directv = importlib.import_module(package.__name__ + ".directv")
favorites = importlib.import_module(package.__name__ + ".favorites")
household = importlib.import_module(package.__name__ + ".household")
alexa = importlib.import_module(package.__name__ + ".alexa_catalog")


def test_verified_links_and_shell_validation():
    assert directv.directv_url("ESPNHD", apple=True) == "dfw://deeplink.directvnow.com/play/channel/ESPNHD"
    assert directv.directv_adb_command("CNNHD") == (
        "am start -a android.intent.action.VIEW "
        "-d dtvnow://deeplink.directvnow.com/play/channel/CNNHD "
        "-n com.att.tv/com.clientapp.MainActivity"
    )
    assert directv.directv_url("WMAQ", apple=True).endswith("/WMAQ")
    assert directv.directv_url("E!HD", apple=False).endswith("/E%21HD")
    for invalid in ("", "CNN; reboot", "../ESPN", "ABC&DEF", "ABC\nDEF"):
        with pytest.raises(ValueError):
            directv.directv_adb_command(invalid)


def test_inherited_provider_duplicates_and_scene_identity():
    shared = {"household_favorites": "ESPN|9068"}
    own = {"favorites_mode": "extend", "favorites": "ESPN|directv:ESPNHD"}
    result = household.effective_favorites(own, shared)
    assert result == [{"name":"ESPN", "number":"9068"}, {"name":"ESPN", "number":"directv:ESPNHD"}]
    assert favorites.household_favorite_superset([shared["household_favorites"], own["favorites"]]) == "ESPN|9068\nESPN|directv:ESPNHD"
    old, _ = alexa.build_voice_catalog({"bar": SimpleNamespace(favorites=result[:1])})
    updated, conflicts = alexa.build_voice_catalog({"bar": SimpleNamespace(favorites=result)})
    assert not conflicts
    by_name = {item.name: item for item in updated}
    assert by_name["CHaRM Watch ESPN"] == old[0]
    assert by_name["CHaRM Watch ESPN DIRECTV"].room_channels == (("bar", "directv:ESPNHD"),)
    assert by_name["CHaRM Watch ESPN DIRECTV"].key != old[0].key


def test_catalog_import_and_shared_logo():
    payload = {"channelInfoList": [
        {"callSign":"ESPNHD", "channelName":"ESPN HD", "networkName":"ESPN", "channelNumber":"206",
         "augmentation":{"constraints":{"isLiveStreamEnabled":True}},
         "imageList":[{"imageType":"chlogo-clb-guide","imageUrl":"https://dfwfis.prod.dtvcdn.com/test"}]},
        {"callSign":"WMAQ", "channelName":"NBC", "augmentation":{"constraints":{"isLiveStreamEnabled":False}}},
    ]}
    imported = directv.import_catalog(payload)
    assert len(imported) == 1
    settings = {"directv_enabled":True,"directv_catalog":imported}
    catalog = directv.catalog_for_settings(settings, [{"name":"ESPN","logo":"https://dvr.local/logo"}])
    item = next(c for c in catalog if c["number"] == "directv:ESPNHD")
    assert item["name"] == "ESPN"
    assert item["channel_number"] == "206"
    assert item["logo"] == "https://dvr.local/logo"
    assert directv.catalog_for_settings({}) == []
    assert directv.catalog_for_settings(settings)[2:]  # national starter catalog remains available
