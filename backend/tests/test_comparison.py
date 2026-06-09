import json

from hub.api.comparisons import compute_diff
from hub.data.models import Capture


def _cap(payload: dict) -> Capture:
    return Capture(module_id="can_reader", name="c", encoding="utf8", data=json.dumps(payload))


def test_diff_flags_function_missing_on_bad_card():
    good = _cap({"0x126": ["01"], "0x127": ["01"]})
    bad = _cap({"0x126": ["01"]})  # aux_out_2 (0x127) gone
    diff = compute_diff(good, bad)
    assert diff["kind"] == "map"
    assert diff["only_in_reference"] == ["0x127"]
    assert diff["identical"] is False


def test_diff_reports_changed_payload():
    good = _cap({"0x124": ["7f"]})
    bad = _cap({"0x124": ["00"]})
    diff = compute_diff(good, bad)
    assert "0x124" in diff["changed"]
