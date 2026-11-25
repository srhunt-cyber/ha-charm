"""Custom Android package picker values must be useful and shell-safe."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest

PATH = Path(__file__).resolve().parents[1] / "custom_components/charm/android_package.py"
SPEC = spec_from_file_location("charm_android_package", PATH)
module = module_from_spec(SPEC)
SPEC.loader.exec_module(module)


@pytest.mark.parametrize("package", [
    "com.getchannels.dvr.app",
    "com.getchannels.dvr.app.beta",
    "com.getchannels.dvr.custom",
    "org.example.channels_tv",
])
def test_custom_package_values_are_accepted(package):
    assert module.normalize_android_package(package) == package
    assert package in module.expected_channels_packages(package)


@pytest.mark.parametrize("value", [
    "com.getchannels.dvr.app;reboot",
    "com.getchannels.dvr.app $(touch /tmp/oops)",
    "com.getchannels.dvr.app\nreboot",
    "../wrong", "-bad.app", "bad-package.name",
    "com.getchannels.dvr." + "x" * 140,
])
def test_custom_package_rejects_shell_metacharacters_or_invalid_ids(value):
    with pytest.raises(ValueError):
        module.normalize_android_package(value)


def test_blank_uses_known_channels_variants():
    assert module.normalize_android_package("") == ""
    assert module.expected_channels_packages(None) == module.KNOWN_CHANNELS_PACKAGES
