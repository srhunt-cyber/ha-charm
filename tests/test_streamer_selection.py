"""Exercise device resolution without requiring a running Home Assistant."""
import ast
from pathlib import Path
from types import SimpleNamespace as NS


def resolver(entries):
    source = Path('custom_components/charm/config_flow.py').read_text()
    function = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == '_resolve_streamer')
    scope = {key: value for key, value in (
        ('CONF_STREAMER_TYPE','streamer_type'), ('STREAMER_APPLE','apple_tv'),
        ('CONF_REMOTE_PROFILE','remote_profile'), ('REMOTE_BRAVIA','bravia'),
        ('CONF_STREAMER_MEDIA','streamer_media'), ('CONF_STREAMER_REMOTE','streamer_remote'),
        ('CONF_ANDROID_ADB_MEDIA','android_adb_media'))}
    scope['ROKU_TYPES'] = ('roku', 'roku_tv')
    scope['er'] = NS(async_get=lambda hass: NS(entities={str(i):e for i,e in enumerate(entries)}))
    exec(compile(ast.Module(body=[function],type_ignores=[]),'<resolver>','exec'),scope)
    return lambda data, old=None: scope['_resolve_streamer'](None,data,old)


def entry(entity, platform='apple_tv', device='tv', disabled=False):
    return NS(entity_id=entity, platform=platform, device_id=device, disabled_by=disabled)


def test_apple_pair_excludes_other_devices_and_disabled_entities():
    run=resolver([entry('media_player.tv'),entry('remote.tv'),entry('remote.other',device='other'),entry('remote.disabled',disabled=True)])
    result=run({'streamer_device':'tv','streamer_type':'apple_tv'})
    assert result['streamer_media']=='media_player.tv'
    assert result['streamer_remote']=='remote.tv'
    assert result['android_adb_media']==''
    assert 'streamer_device' not in result


def test_android_pair_and_adb_without_cast_or_unrelated_adb():
    run=resolver([entry('media_player.tv','androidtv_remote'),entry('remote.tv','androidtv_remote'),entry('media_player.cast','cast'),entry('media_player.adb','androidtv'),entry('media_player.other_adb','androidtv','other')])
    result=run({'streamer_device':'tv','streamer_type':'android_tv'})
    assert result['streamer_media']=='media_player.tv'
    assert result['streamer_remote']=='remote.tv'
    assert result['android_adb_media']=='media_player.adb'


def test_ambiguity_requires_manual_override():
    run=resolver([entry('media_player.one'),entry('media_player.two'),entry('remote.tv')])
    assert run({'streamer_device':'tv','streamer_type':'apple_tv'})['streamer_media']==''
    assert run({'streamer_device':'tv','streamer_type':'apple_tv','streamer_media':'media_player.two'})['streamer_media']=='media_player.two'


def test_changing_device_replaces_old_bindings_but_keeps_explicit_override():
    run=resolver([entry('media_player.tv'),entry('remote.tv')])
    old={'streamer_media':'media_player.old','streamer_remote':'remote.old'}
    result=run({**old,'streamer_device':'tv','streamer_type':'apple_tv'},old)
    assert result['streamer_media']=='media_player.tv'
    assert result['streamer_remote']=='remote.tv'
    assert run({**old,'streamer_device':'tv','streamer_type':'apple_tv','streamer_remote':'remote.manual'},old)['streamer_remote']=='remote.manual'
    assert run(old,old)==old


def test_roku_selects_only_matching_roku_entities():
    run = resolver([entry("media_player.tv", "roku"), entry("remote.tv", "roku"),
                    entry("media_player.other", "androidtv"), entry("remote.apple")])
    for mode in ("roku", "roku_tv"):
        result = run({"streamer_device": "tv", "streamer_type": mode})
        assert result["streamer_media"] == "media_player.tv"
        assert result["streamer_remote"] == "remote.tv"
        assert not result["android_adb_media"]
