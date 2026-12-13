#!/usr/bin/env python3
"""
Position-slider scrubbing in the MIDI File editor (offscreen).

The slider is built disabled, because nothing can be scrubbed before a file is
loaded. Nothing ever enabled it again, so scrubbing by dragging the slider was
permanently dead: the widget could not be clicked at all. These tests pin the
enabling, and the drag preview that makes the drag visible.
"""

import os
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import mido
from mido import Message, MetaMessage, MidiFile, MidiTrack
from PySide6.QtWidgets import QApplication

from jdxi_editor.midi.io.helper import MidiIOHelper
from jdxi_editor.ui.editors.midi_player.editor import MidiFilePlayer


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def _song(path: Path, bars: int = 8, name: str = "song.mid") -> str:
    """``bars`` bars of 4/4 at 120 BPM, so 2 seconds per bar."""
    mid = MidiFile(type=1, ticks_per_beat=480)
    track = MidiTrack()
    mid.tracks.append(track)
    track.append(MetaMessage("set_tempo", tempo=500000, time=0))
    for _ in range(bars):
        track.append(Message("note_on", note=60, velocity=90, channel=0, time=0))
        track.append(Message("note_off", note=60, velocity=0, channel=0, time=1920))
    file_path = path / name
    mid.save(file_path)
    return str(file_path)


def _empty_song(path: Path) -> str:
    """A file with no duration: there is no position to scrub to."""
    mid = MidiFile(type=1, ticks_per_beat=480)
    mid.tracks.append(MidiTrack())
    file_path = path / "empty.mid"
    mid.save(file_path)
    return str(file_path)


def _make_player(app, path: str) -> MidiFilePlayer:
    helper = Mock(spec=MidiIOHelper)
    helper.midi_out = Mock()
    helper.midi_out.send_message = lambda b: None
    editor = MidiFilePlayer(midi_helper=helper)
    with patch.object(editor, "_notify_pattern_sequencer_file_loaded"):
        assert editor.midi_load_file_from_path(path, update_recent_files=False)
    return editor


@pytest.fixture
def player(app, tmp_path):
    editor = _make_player(app, _song(tmp_path))
    yield editor
    editor.transport_controller.shutdown()
    editor.close()
    app.processEvents()


def test_slider_starts_disabled_before_a_file_is_loaded(app):
    """Nothing to scrub yet, so the slider is correctly inert."""
    helper = Mock(spec=MidiIOHelper)
    helper.midi_out = Mock()
    editor = MidiFilePlayer(midi_helper=helper)
    try:
        assert not editor.midi_file.position_slider.isEnabled()
    finally:
        editor.transport_controller.shutdown()
        editor.close()
        app.processEvents()


def test_slider_is_enabled_once_a_file_is_loaded(player):
    """
    The regression this file exists for.

    The slider was created with ``setEnabled(False)`` and nothing ever called
    ``setEnabled(True)``, so it stayed dead for the life of the editor.
    """
    assert player.midi_file.position_slider.isEnabled()


def test_slider_range_matches_the_file_duration(player):
    """8 bars of 4/4 at 120 BPM is 16 seconds."""
    slider = player.midi_file.position_slider
    assert slider.minimum() == 0
    assert slider.maximum() == int(player.midi_state.file_duration_seconds)
    assert slider.maximum() == 16


def test_a_zero_duration_file_is_not_scrubbable(app, tmp_path):
    """
    An empty file leaves the slider disabled.

    Its range would be 0-0, so there is nowhere to drag to; enabling it would
    offer a control that cannot do anything.
    """
    editor = _make_player(app, _empty_song(tmp_path))
    try:
        assert editor.midi_state.file_duration_seconds == 0
        assert not editor.midi_file.position_slider.isEnabled()
    finally:
        editor.transport_controller.shutdown()
        editor.close()
        app.processEvents()


def test_releasing_the_handle_seeks_to_that_position(player):
    slider = player.midi_file.position_slider
    with patch.object(player.transport_controller, "seek_seconds") as seek:
        slider.setValue(10)
        slider.sliderReleased.emit()
    seek.assert_called_once_with(10.0)


def test_dragging_previews_without_seeking(player):
    """
    Dragging must not seek on every intermediate position.

    Seeking per step would restart playback from each value the handle passes
    through on its way to the target.
    """
    slider = player.midi_file.position_slider
    with patch.object(player.transport_controller, "seek_seconds") as seek:
        for value in (2, 4, 6, 8):
            slider.sliderMoved.emit(value)
        assert not seek.called


def test_dragging_moves_the_label_and_playhead(player):
    """
    Without this the drag is invisible.

    ``_on_transport_position_changed`` leaves the slider alone while it is held
    but keeps the label on the playback position, and while stopped it does not
    fire at all -- so nothing moved until the handle was released.
    """
    with patch.object(
        player.midi_file.midi_track_viewer, "set_playhead"
    ) as set_playhead:
        player.midi_file.position_slider.sliderMoved.emit(6)
    set_playhead.assert_called_once_with(6.0)
    assert "0:06" in player.midi_file.position_label.text()


def test_seeking_actually_moves_the_transport(player):
    """The seek the slider performs has to land where it was asked to."""
    player.transport_controller.seek_seconds(12.0)
    assert player.transport_controller.position_seconds == pytest.approx(12.0, abs=0.5)


def test_scrub_is_ignored_with_no_file_loaded(app):
    """The handlers must be safe even if a signal arrives with nothing loaded."""
    helper = Mock(spec=MidiIOHelper)
    helper.midi_out = Mock()
    editor = MidiFilePlayer(midi_helper=helper)
    try:
        with patch.object(editor.transport_controller, "seek_seconds") as seek:
            editor.midi_scrub_position()
            editor.midi_scrub_preview(5)
        assert not seek.called
    finally:
        editor.transport_controller.shutdown()
        editor.close()
        app.processEvents()


def test_track_edits_keep_the_slider_in_step(player, tmp_path):
    """
    The track-viewer path sets the range too, and must agree about enabling.

    Range and enabled state were set in different places, which is how the
    slider ended up with a correct range and no way to use it.
    """
    longer = MidiFile(type=1, ticks_per_beat=480)
    track = MidiTrack()
    longer.tracks.append(track)
    track.append(MetaMessage("set_tempo", tempo=500000, time=0))
    for _ in range(16):
        track.append(Message("note_on", note=60, velocity=90, channel=0, time=0))
        track.append(Message("note_off", note=60, velocity=0, channel=0, time=1920))

    player._on_track_viewer_file_changed(longer)

    slider = player.midi_file.position_slider
    assert slider.isEnabled()
    assert slider.maximum() == int(player.midi_state.file_duration_seconds)
    assert slider.maximum() == 32
