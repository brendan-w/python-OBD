"""Regression tests for the first 0100 exchange during automatic detection."""
from unittest.mock import Mock, patch

import pytest

from obd.elm327 import ELM327


FRAME = b"7E8 06 41 00 BE 3E B8 13\r>"


def detect(chunks):
    elm = object.__new__(ELM327)
    port = Mock()
    elm._ELM327__port = port
    replies = [b"OK\r>"] + chunks
    port.in_waiting = len(replies[0])

    def read(size):
        data = replies.pop(0)
        assert len(data) <= size
        port.in_waiting = len(replies[0]) if replies else 0
        return data

    port.read.side_effect = read
    with patch("obd.elm327.time.sleep"):
        result = elm.auto_protocol()
    return result, elm, [call.args[0] for call in port.write.call_args_list], replies


@pytest.mark.parametrize("notice", [
    b"SEARCHING...\r",
    b"0100\rSEARCHING...\r",
    b"searching...\r\n",
])
def test_search_timeout_does_not_send_atdpn(notice):
    # The late ECU frame would otherwise be consumed as the protocol number.
    ok, _, writes, remaining = detect([notice, b"", FRAME, b"A8\r>"])
    assert not ok
    assert writes == [b"ATSP0\r", b"0100\r"]
    assert remaining == [FRAME, b"A8\r>"]


@pytest.mark.parametrize("reply", [[FRAME], [b"SEARCH", b"ING...\r", FRAME]])
def test_complete_search_reads_protocol(reply):
    ok, elm, writes, remaining = detect(reply + [b"A8\r>"])
    assert ok
    assert elm.protocol_id() == "8"
    assert writes == [b"ATSP0\r", b"0100\r", b"ATDPN\r"]
    assert not remaining


def test_search_unable_to_connect():
    ok, _, writes, _ = detect([b"SEARCHING...\rUNABLE TO CONNECT\r>"])
    assert not ok
    assert writes == [b"ATSP0\r", b"0100\r"]
