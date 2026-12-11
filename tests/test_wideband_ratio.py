import pytest

from obd import commands, Unit
from obd.protocols import ISO_9141_2, ISO_15765_4_11bit_500k


def decode(cmd, frame):
    protocol = ISO_9141_2(["48 6B 09 41 00 FF FF FF FF FF"])
    return cmd(protocol([frame]))


def test_reported_current_and_ratio():
    response = decode(commands.O2_S1_WR_CURRENT, "48 6B 09 41 34 7B D1 7F CC C8")
    assert response.value == -0.203125 * Unit.milliampere
    assert response.equivalence_ratio() == 0.967315673828125 * Unit.ratio


@pytest.mark.parametrize("pid", range(0x34, 0x3c))
def test_stoichiometric_reading(pid):
    response = decode(commands[1][pid], "48 6B 09 41 %02X 80 00 80 00 00" % pid)
    assert response.equivalence_ratio() == 1 * Unit.ratio
    assert response.equivalence_ratio(max_ratio=4) == 2 * Unit.ratio


def test_missing_or_unrelated_response_has_no_ratio():
    assert commands.O2_S1_WR_CURRENT([]).equivalence_ratio() is None
    partial = decode(commands.O2_S1_WR_CURRENT, "48 6B 09 41 34 80 00")
    assert partial.messages  # The legacy parser accepted the short reply.
    assert partial.equivalence_ratio() is None
    assert decode(commands.RPM, "48 6B 09 41 0C 80 00 00").equivalence_ratio() is None


def test_can_frame_uses_only_the_declared_data_and_default_scale():
    protocol = ISO_15765_4_11bit_500k([])
    response = commands.O2_S1_WR_CURRENT(protocol(["7E8 06 41 34 80 00 80 00 AA"]))
    assert response.equivalence_ratio(max_ratio=0) == 1 * Unit.ratio
    assert response.value == 0 * Unit.milliampere
