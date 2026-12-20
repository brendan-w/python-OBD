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


@pytest.mark.parametrize("protocol, frame", [
    (ISO_15765_4_11bit_500k([]), "7E8 03 41 34 7B D1 7F CC FF"),
    (ISO_9141_2(["48 6B 09 41 00 FF FF FF FF FF"]), "48 6B 09 41 34 7B 00"),
])
def test_repeated_decode_does_not_use_padding_as_ratio_data(protocol, frame):
    messages = protocol([frame])
    command = commands.O2_S1_WR_CURRENT
    response = command(messages)
    assert response.equivalence_ratio() is None
    assert command(messages).equivalence_ratio() is None
    assert command(response.messages).equivalence_ratio() is None


def test_ratio_and_current_use_the_same_engine_reply():
    protocol = ISO_15765_4_11bit_500k(["7E8 06 41 00 FF FF FF FF 00",
                                      "7E9 06 41 00 00 00 00 00 00"])
    messages = protocol(["7E9 06 41 34 80 00 80 00 FF",
                         "7E8 06 41 34 40 00 81 00 FF"])
    response = commands.O2_S1_WR_CURRENT(messages)
    assert response.equivalence_ratio() == 0.5 * Unit.ratio
    assert response.value == 1 * Unit.milliampere
