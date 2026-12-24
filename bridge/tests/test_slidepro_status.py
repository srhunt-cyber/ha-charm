import unittest
from pathlib import Path
from unittest.mock import patch
import bridge as b


class SlideProStatus(unittest.TestCase):
    def test_report_includes_usb_guard_and_raw_rule(self):
        node = Path("/dev/input/event9")
        raw = Path("/dev/hidraw9")
        config = {"bridge_id": "test", "remotes": [], "mqtt": {"enabled": True}}
        with (patch.object(b, "slide_nodes", return_value=iter([(node, b.SLIDE_ADDRESS)])),
              patch.object(b, "raw_nodes", return_value=iter([(raw, b.SLIDE_ADDRESS)])),
              patch.object(b, "properties", return_value={"CHARM_REMOTE": "1", "CHARM_S6V_RAW": "1"}),
              patch.object(b, "logind_open", return_value=False),
              patch("builtins.print") as printer):
            b.report(config)
        printer.assert_any_call(node, "guard present, logind has no open handle")
        printer.assert_any_call(raw, "vendor rule", "1")
