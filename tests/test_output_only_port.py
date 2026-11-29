"""
An output on its own is a connection.

A SoundFont is a MIDI destination with no input of its own, and a machine may
offer no MIDI input at all. Opening the output was refused unless an input
came with it, so the MIDI Player, the keyboard and the editors all sent into
a closed port -- while FluidSynth's Test Note, which does not go through
MIDI, was still heard.
"""

import os
import sys
from unittest.mock import Mock

sys.path.insert(0, os.path.abspath("."))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from jdxi_editor.midi.io.helper import MidiIOHelper


@pytest.fixture
def helper(monkeypatch):
    """The shared helper, with the ports faked and never really opened."""
    helper = MidiIOHelper()
    monkeypatch.setattr(helper, "close_ports", lambda: None)
    monkeypatch.setattr(helper, "identify_device", lambda: None)
    return helper


def test_an_output_alone_is_opened(helper, monkeypatch):
    opened = []
    monkeypatch.setattr(
        helper, "open_input_port", lambda name: opened.append(("in", name)) or True
    )
    monkeypatch.setattr(
        helper, "open_output_port", lambda name: opened.append(("out", name)) or True
    )

    assert helper.set_midi_ports("", "SoundFont (JD-Xi Editor)") is True
    assert opened == [("out", "SoundFont (JD-Xi Editor)")], "the input was opened too"


def test_an_input_alone_is_opened(helper, monkeypatch):
    opened = []
    monkeypatch.setattr(
        helper, "open_input_port", lambda name: opened.append(("in", name)) or True
    )
    monkeypatch.setattr(
        helper, "open_output_port", lambda name: opened.append(("out", name)) or True
    )

    assert helper.set_midi_ports("Some Keyboard", "") is True
    assert opened == [("in", "Some Keyboard")]


def test_neither_is_not_a_connection(helper, monkeypatch):
    monkeypatch.setattr(helper, "open_input_port", lambda name: True)
    monkeypatch.setattr(helper, "open_output_port", lambda name: True)

    assert helper.set_midi_ports("", "") is False
    assert helper.connect_port_names("", "") is False


def test_an_output_asked_for_and_refused_is_a_failure(helper, monkeypatch):
    monkeypatch.setattr(helper, "open_input_port", lambda name: True)
    monkeypatch.setattr(helper, "open_output_port", lambda name: False)

    assert helper.set_midi_ports("", "Gone Away") is False


def test_half_a_jdxi_still_closes_the_half_that_opened(helper, monkeypatch):
    """Both asked for, one fails: the pair still stands or falls together."""
    midi_in = Mock()
    midi_in.is_port_open.return_value = True
    monkeypatch.setattr(helper, "midi_in", midi_in, raising=False)
    monkeypatch.setattr(helper, "open_input_port", lambda name: True)
    monkeypatch.setattr(helper, "open_output_port", lambda name: False)

    assert helper.set_midi_ports("JD-Xi", "JD-Xi") is False
    midi_in.close_port.assert_called_once()


def test_auto_connect_still_needs_both_halves_of_a_jdxi(helper, monkeypatch):
    """Reading the instrument into the editors needs the input."""
    monkeypatch.setattr(helper, "get_input_ports", lambda: [])
    monkeypatch.setattr(helper, "get_output_ports", lambda: ["JD-Xi"])
    monkeypatch.setattr(helper, "open_output_port", lambda name: True)

    assert helper.auto_connect_jdxi() is False
