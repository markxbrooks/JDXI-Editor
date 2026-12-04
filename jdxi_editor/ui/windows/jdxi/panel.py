"""
The JD-Xi faceplate.

instrument_panel.ui is the 1000 x 230 panel, with one empty host for each
group of controls at its place on the picture. This module fills the hosts
with the display, part buttons, sliders, and step buttons, and keeps each
host on its place in the picture as the panel is stretched.
"""

from pathlib import Path

from PySide6.QtCore import QEvent, QFile, QRect, Qt, QTimer
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import QGridLayout, QLabel, QWidget

from jdxi_editor.core.jdxi import JDXi
from jdxi_editor.ui.style.editor_style import panel_rules
from jdxi_editor.core.synth.type import JDXiSynth
from jdxi_editor.ui.image.instrument import draw_instrument_pixmap
from jdxi_editor.ui.windows.jdxi.containers import (
    add_digital_display,
    add_effects_container,
    add_favorite_button_container,
    add_octave_and_arp_buttons,
    add_sequencer_container,
    add_slider_container,
    add_title_container,
    create_parts_container
)
from jdxi_editor.ui.windows.jdxi.containers.helper import add_tone_program_container
from jdxi_editor.ui.windows.jdxi.containers.parts import create_parts_button_specs
from jdxi_editor.ui.windows.jdxi.containers.program import build_program_button_specs
from jdxi_editor.ui.windows.jdxi.containers.sequencer import STEP_PITCH, STEPS_INSET
from jdxi_editor.ui.windows.jdxi.containers.tone import build_tone_button_specs
from jdxi_editor.ui.windows.jdxi.editor_type import EditorType

_UI = Path(__file__).with_name("instrument_panel.ui")

#: the hosts in instrument_panel.ui, one per group of controls
HOSTS = (
    "title_host",
    "display_host",
    "octave_arp_host",
    "parts_host",
    "program_host",
    "tone_host",
    "sliders_host",
    "effects_host",
    "favorite_host",
    "sequencer_host",
)


def load_instrument_form() -> QWidget:
    """The empty faceplate from Qt Designer."""
    loader = QUiLoader()
    file = QFile(str(_UI))
    if not file.open(QFile.OpenModeFlag.ReadOnly):
        raise OSError(f"Could not open {_UI}")
    try:
        form = loader.load(file)
    finally:
        file.close()
    if form is None:
        raise RuntimeError(f"Could not load {_UI}")
    return form


def _host(form: QWidget, name: str) -> QWidget:
    widget = form.findChild(QWidget, name)
    if widget is None:
        raise RuntimeError(f"Faceplate is missing {name}")
    return widget


class InstrumentFaceplate(QWidget):
    """The panel: the instrument picture, with the hosts laid over it."""

    def __init__(self, form: QWidget):
        super().__init__()
        self.form = form
        form.setParent(self)
        self.setObjectName("instrument_faceplate")
        self._init_styling()
        self.image_label = self.create_image_label()
        self._init_hosts()
        self._init_sequencer()
        self.image_label.lower()

    def _init_styling(self):
        # The legends inside take the skin's ink unless they letter themselves
        self.setStyleSheet(panel_rules())
        dimensions = JDXi.UI.Dimensions.INSTRUMENT
        self._panel_height = dimensions.PANEL_HEIGHT
        self.setFixedHeight(self._panel_height)
        self.setMinimumWidth(dimensions.WIDTH)

    def _init_hosts(self):
        form = self.form
        self.hosts = {name: _host(form, name) for name in HOSTS}
        #: each host's rectangle on the 1000 x 230 panel, as drawn in Designer
        self.designed = {name: QRect(host.geometry()) for name, host in self.hosts.items()}
        for host in self.hosts.values():
            host.installEventFilter(self)

    def _init_sequencer(self):
        sequencer = self.hosts["sequencer_host"]
        self._step_grid = sequencer.findChild(QGridLayout, "step_grid")

    def create_image_label(self):
        """create image label"""
        image_label = QLabel(self)
        image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        image_label.setScaledContents(True)
        image_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        image_label.setPixmap(draw_instrument_pixmap())
        return image_label

    def scaled(self, rect: QRect) -> QRect:
        """
        ``rect`` on the 1000 x 230 panel, where it falls on this one.

        :param rect: QRect in panel design coordinates
        :return: QRect in this widget's coordinates
        """
        dimensions = JDXi.UI.Dimensions.INSTRUMENT
        sx = self.width() / dimensions.WIDTH
        sy = self.height() / dimensions.PANEL_HEIGHT
        return QRect(
            round(rect.x() * sx),
            round(rect.y() * sy),
            round(rect.width() * sx),
            round(rect.height() * sy),
        )

    def apply_width(self, width: int) -> int:
        """
        Set the panel's depth for an instrument ``width`` px wide.

        Called by the window on resize rather than from resizeEvent here,
        where setting the height is undone by the resize that is still in
        progress.

        :param width: int the instrument's width in px
        :return: int the depth it was given
        """
        wanted = JDXi.UI.Dimensions.INSTRUMENT.panel_height_for(width)
        if wanted != self._panel_height:
            self._panel_height = wanted
            self.setFixedHeight(wanted)
        return wanted

    def resizeEvent(self, event):
        self.image_label.setGeometry(self.rect())
        self.image_label.lower()
        self._place_hosts()
        super().resizeEvent(event)

    def _place_hosts(self) -> None:
        self.form.setGeometry(self.rect())
        if self._step_grid is not None:
            # The steps spread with the picture, so each stays under its
            # stretch of the measure lines; floored, so the last step cannot
            # run past the panel
            sx = self.width() / JDXi.UI.Dimensions.INSTRUMENT.WIDTH
            self._step_grid.setHorizontalSpacing(
                int(STEP_PITCH * sx) - JDXi.UI.Dimensions.SEQUENCER.SQUARE_SIZE
            )
            self.hosts["sequencer_host"].layout().setContentsMargins(round(STEPS_INSET * sx), 0, 0, 0)
        for name, host in self.hosts.items():
            host.setGeometry(self.scaled(self.designed[name]))
            layout = host.layout()
            if layout is not None:
                layout.setGeometry(host.contentsRect())
            self._mask(host)

    @staticmethod
    def _mask(host: QWidget) -> None:
        # Hosts overlap, as the groups did on the old panel. Masked to their
        # controls, a host only takes the clicks that land on one of them,
        # and the group beneath stays usable.
        try:
            region = host.childrenRegion()
        except RuntimeError:
            return
        if not region.isEmpty():
            host.setMask(region)

    def eventFilter(self, watched, event):
        if event.type() in (QEvent.Type.LayoutRequest, QEvent.Type.Resize, QEvent.Type.Show):
            QTimer.singleShot(0, lambda host=watched: self._mask(host))
        return False


def build_faceplate(window) -> InstrumentFaceplate:
    """
    Build the faceplate and attach its controls to `window`.

    :param window: JDXiWindow
    :return: InstrumentFaceplate
    """
    form = load_instrument_form()
    helper = window.midi_helper

    window.digital_display = add_digital_display(
        _host(form, "display_host"),
        window,
        digital_font_family=window.digital_font_family,
    )
    add_title_container(_host(form, "title_host"))
    specs = create_parts_button_specs(
        {
            EditorType.DIGITAL_SYNTH_1: lambda: window.show_editor(EditorType.DIGITAL_SYNTH_1),
            EditorType.DIGITAL_SYNTH_2: lambda: window.show_editor(EditorType.DIGITAL_SYNTH_2),
            EditorType.DRUM_KIT: lambda: window.show_editor(EditorType.DRUM_KIT),
            EditorType.ANALOG_SYNTH: lambda: window.show_editor(EditorType.ANALOG_SYNTH),
            EditorType.ARPEGGIATOR: lambda: window.show_editor(EditorType.ARPEGGIATOR),
        }
    )

    window.parts_container, window.part_buttons = create_parts_container(
        _host(form, "parts_host"), specs,
        on_select_synth=window.select_synth,
    )
    window.synth_buttons = {
        JDXiSynth.DIGITAL_SYNTH_1: window.part_buttons[EditorType.DIGITAL_SYNTH_1],
        JDXiSynth.DIGITAL_SYNTH_2: window.part_buttons[EditorType.DIGITAL_SYNTH_2],
        JDXiSynth.ANALOG_SYNTH: window.part_buttons[EditorType.ANALOG_SYNTH],
        JDXiSynth.DRUM_KIT: window.part_buttons[EditorType.DRUM_KIT],
    }
    window.arp_button = window.part_buttons[EditorType.ARPEGGIATOR]

    (
        window.octave_down,
        window.octave_up,
        window.arpeggiator_button,
        window.key_hold_button,
    ) = add_octave_and_arp_buttons(_host(form, "octave_arp_host"), window._midi_send_octave)

    window.vocal_effects_button, window.effects_button = add_effects_container(
        _host(form, "effects_host"),
        lambda: window.show_editor(EditorType.VOCAL_FX),
        lambda: window.show_editor(EditorType.EFFECTS),
    )
    program_down_button_spec, program_up_button_spec = build_program_button_specs()
    window.program_down_button, window.program_up_button = add_tone_program_container(
        _host(form, "program_host"), label_text="Program", down_button_spec=program_down_button_spec, up_button_spec=program_up_button_spec
    )
    tone_down_button_spec, tone_up_button_spec = build_tone_button_specs()
    window.tone_down_button, window.tone_up_button = add_tone_program_container(
        _host(form, "tone_host"), label_text="Tone", down_button_spec=tone_down_button_spec, up_button_spec=tone_up_button_spec
    )
    # --- Connect buttons to functions
    window.tone_down_button.clicked.connect(window.preset_previous)
    window.tone_up_button.clicked.connect(window.preset_next)
    window.sequencer_buttons = add_sequencer_container(
        _host(form, "sequencer_host"),
        midi_helper=helper,
        on_context_menu=window.show_favorite_context_menu,
        on_save_favorite=window.save_favorite,
    )
    window.favorite_button = add_favorite_button_container(_host(form, "favorite_host"))
    window.panel_sliders = add_slider_container(_host(form, "sliders_host"), helper)

    face = InstrumentFaceplate(form)
    window.image_label = face.image_label
    return face
