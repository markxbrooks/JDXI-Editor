"""
The PCM waveforms of a Digital partial, browsed by family.

The 160 waves, a search, favourites (remembered) and Try: a wave chosen is set
on the partial at once and a short note plays it, so the arrows go through the
waves by ear. Cancel puts the wave back. OK is one Undo step.
"""

from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from jdxi_editor.midi.data.pcm.waves import PCM_WAVES

FAVOURITES_KEY = "digital/pcm_favourites"
TRY_KEY = "digital/pcm_try"
TRY_NOTE = 60  # C4
TRY_VELOCITY = 100
TRY_LENGTH_MS = 600

FAMILIES: dict[str, tuple[int, ...]] = {
    "Synth & Lead": tuple(range(1, 28)) + (82,),
    "Bass": tuple(range(28, 36)) + tuple(range(134, 139)),
    "Bell & Metallic": tuple(range(36, 45)),
    "Voice & Formant": tuple(range(45, 63)),
    "Pad & Strings": tuple(n for n in range(63, 90) if n != 82)
    + tuple(range(139, 146)),
    "FX & Noise": tuple(range(90, 97)),
    "Hit & Drum": tuple(range(97, 109)),
    "Keys & Organ": tuple(range(109, 127)),
    "Guitar": tuple(range(127, 134)),
    "Brass & Wind": tuple(range(146, 157)),
    "Ethnic": tuple(range(157, 161)),
}
ALL, STARRED = "__all__", "__starred__"


def wave_name(number: int) -> str:
    """The wave's name without its number. 1 is Calc.Saw."""
    text = PCM_WAVES[number] if 0 <= number < len(PCM_WAVES) else str(number)
    return text.split(": ", 1)[1] if ": " in text else text


def family_of(number: int) -> str:
    for family, numbers in FAMILIES.items():
        if number in numbers:
            return family
    return ""


def matches(number: int, text: str) -> bool:
    """Words in the name, in any order, or the start of the number."""
    text = text.strip().lower()
    if not text:
        return True
    if text.isdigit():
        return str(number).startswith(text.lstrip("0") or "0")
    name = wave_name(number).lower()
    return all(
        word in name or word in family_of(number).lower() for word in text.split()
    )


def _settings() -> QSettings:
    from jdxi_editor.project import __organization_name__, __program__

    return QSettings(__organization_name__, __program__)


def favourites(settings: Optional[QSettings] = None) -> set[int]:
    settings = settings or _settings()
    raw = settings.value(FAVOURITES_KEY, "")
    try:
        return {int(part) for part in str(raw or "").split(",") if part.strip()}
    except ValueError:
        return set()


def set_favourites(numbers: set[int], settings: Optional[QSettings] = None) -> None:
    (settings or _settings()).setValue(
        FAVOURITES_KEY, ",".join(str(n) for n in sorted(numbers))
    )


class WaveBrowser(QDialog):
    """Choose the PCM wave of a partial: families, search, favourites, try by ear."""

    def __init__(
        self,
        wave,
        play_note: Optional[Callable[[int, int], None]] = None,
        title: str = "",
        history=None,
        parent: Optional[QWidget] = None,
        settings: Optional[QSettings] = None,
    ):
        super().__init__(parent)
        self.wave = wave
        self.play_note = play_note  # (note, velocity); velocity 0 is note off
        self.history = history
        self.settings = settings or _settings()
        self.original = int(wave.value())
        self.starred = favourites(self.settings)
        self._note_timer = QTimer(self)
        self._note_timer.setSingleShot(True)
        self._note_timer.timeout.connect(self._note_off)
        self._sounding = False
        self.setWindowTitle(title or "PCM wave")
        self.resize(560, 520)

        root = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by name or number…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.refresh)
        root.addWidget(self.search)
        row = QHBoxLayout()
        self.families = QListWidget()
        self.families.setFixedWidth(170)
        for key, label in [(ALL, "All waves"), (STARRED, "★ Favourites")] + [
            (family, family) for family in FAMILIES
        ]:
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, key)
            self.families.addItem(item)
        self.families.currentRowChanged.connect(self.refresh)
        row.addWidget(self.families)
        self.waves = QListWidget()
        self.waves.currentItemChanged.connect(self._chosen)
        self.waves.itemDoubleClicked.connect(lambda _item: self.accept())
        row.addWidget(self.waves, 1)
        root.addLayout(row, 1)

        bottom = QHBoxLayout()
        self.try_box = QCheckBox("Try: set it and play a note")
        self.try_box.setToolTip(
            "Each wave chosen is set on the partial and plays C4 on the part's channel"
        )
        self.try_box.setChecked(
            str(self.settings.value(TRY_KEY, "true")).lower() == "true"
        )
        self.try_box.toggled.connect(
            lambda on: self.settings.setValue(TRY_KEY, "true" if on else "false")
        )
        self.try_box.setEnabled(play_note is not None)
        bottom.addWidget(self.try_box)
        self.star = QPushButton("☆")
        self.star.setToolTip("Add to or remove from the favourites")
        self.star.setFixedWidth(36)
        self.star.clicked.connect(self.toggle_star)
        bottom.addWidget(self.star)
        bottom.addStretch()
        self.status = QLabel("")
        bottom.addWidget(self.status)
        root.addLayout(bottom)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        family = family_of(self.original)
        start = list(FAMILIES).index(family) + 2 if family else 0
        self.families.setCurrentRow(start)
        self._select(self.original)
        self.search.setFocus()

    def refresh(self, *_args) -> None:
        item = self.families.currentItem()
        key = item.data(Qt.ItemDataRole.UserRole) if item is not None else ALL
        text = self.search.text()
        if text.strip():
            numbers = range(1, len(PCM_WAVES))
        elif key == STARRED:
            numbers = sorted(self.starred)
        elif key == ALL:
            numbers = range(1, len(PCM_WAVES))
        else:
            numbers = FAMILIES[key]
        current = self.current_number()
        self.waves.blockSignals(True)
        self.waves.clear()
        for number in numbers:
            if not matches(number, text):
                continue
            star = "★ " if number in self.starred else ""
            row_item = QListWidgetItem(f"{star}{number:03d}  {wave_name(number)}")
            row_item.setData(Qt.ItemDataRole.UserRole, number)
            row_item.setToolTip(family_of(number))
            self.waves.addItem(row_item)
        self.waves.blockSignals(False)
        if current is not None:
            self._select(current, play=False)
        self.status.setText(f"{self.waves.count()} waves")

    def _select(self, number: int, play: bool = False) -> None:
        for row in range(self.waves.count()):
            if self.waves.item(row).data(Qt.ItemDataRole.UserRole) == number:
                if not play:
                    self.waves.blockSignals(True)
                self.waves.setCurrentRow(row)
                self.waves.blockSignals(False)
                self._show_star(number)
                return

    def current_number(self) -> Optional[int]:
        item = self.waves.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else None

    def _chosen(self, item, _previous=None) -> None:
        if item is None:
            return
        number = item.data(Qt.ItemDataRole.UserRole)
        self._show_star(number)
        if self.try_box.isChecked() and self.play_note is not None:
            self._set_wave(number, remember=False)
            self._note_off()
            self.play_note(TRY_NOTE, TRY_VELOCITY)
            self._sounding = True
            self._note_timer.start(TRY_LENGTH_MS)

    def _set_wave(self, number: int, remember: bool) -> None:
        """Set the wave. *remember* False: a try, not an Undo step of its own."""
        if int(self.wave.value()) == int(number):
            return
        if remember or self.history is None:
            self.wave.setValue(int(number))
            return
        with self.history.replaying_values():
            self.wave.setValue(int(number))

    def _note_off(self) -> None:
        if self._sounding and self.play_note is not None:
            self.play_note(TRY_NOTE, 0)
        self._sounding = False

    def toggle_star(self) -> None:
        number = self.current_number()
        if number is None:
            return
        self.starred ^= {number}
        set_favourites(self.starred, self.settings)
        self.refresh()
        self._show_star(number)

    def _show_star(self, number: int) -> None:
        self.star.setText("★" if number in self.starred else "☆")

    def accept(self) -> None:
        number = self.current_number()
        self._note_off()
        if number is not None:
            self._set_wave(
                self.original, remember=False
            )  # the step starts from the original wave
            if int(number) != int(self.original):
                self._set_wave(int(number), remember=True)
        super().accept()

    def reject(self) -> None:
        self._note_off()
        self._set_wave(self.original, remember=False)
        super().reject()
