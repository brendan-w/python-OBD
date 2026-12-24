from unittest.mock import patch

import obd


def test_unwatch_other_callback_keeps_the_command():
    with patch("obd.obd.OBD.__init__", return_value=None):
        connection = obd.Async()

    def callback(_):
        pass

    connection.watch(obd.commands.RPM, callback=callback, force=True)
    initial = connection.query(obd.commands.RPM)

    # not registered, nothing to remove
    connection.unwatch(obd.commands.RPM, callback=print)
    assert connection.query(obd.commands.RPM) is initial

    connection.unwatch(obd.commands.RPM, callback=callback)
    assert connection.query(obd.commands.RPM) is not initial
