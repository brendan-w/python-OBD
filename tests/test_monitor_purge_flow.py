from obd import Unit, commands
from obd.protocols import ISO_15765_4_11bit_500k


def test_purge_flow_keeps_both_results_with_the_same_test_id():
    # Mode 06 response recorded on a 2019 Hyundai Tucson in issue #302.
    frames = [
        "7E8 10 13 46 3D 88 81 00 00",
        "7E8 21 00 00 00 00 3D 88 FE",
        "7E8 22 00 00 00 00 00 00 00",
    ]
    messages = ISO_15765_4_11bit_500k([])(frames)
    monitor = commands.MONITOR_PURGE_FLOW(messages).value
    assert len(monitor) == 2
    count, pressure = monitor.tests
    assert count.tid == pressure.tid == 0x88
    for result, unit in [(count, Unit.count), (pressure, Unit.pascal)]:
        for quantity in (result.value, result.min, result.max):
            assert quantity.units == unit
            assert quantity.magnitude == 0
    assert monitor[0x88] is pressure
    assert monitor[0x01].is_null()
