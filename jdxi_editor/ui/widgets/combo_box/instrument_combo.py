"""
Searchable Filterable ComboBox Widget

This module provides a reusable combo box widget that supports:
1. Searchable filtering by text
2. Category/group filtering
3. Bank filtering (optional)
4. Unfilterable mode (show all items)
5. Proper MIDI value mapping when filtered

The widget maintains a mapping between filtered combo box indices and original values,
ensuring MIDI commands are sent correctly even when the list is filtered.

Classes:
--------
- SearchableFilterableComboBox: A combo box with search, category, and bank filtering capabilities.
"""

import re
from typing import Any, Callable, List, Optional

from decologr import Decologr as log
from PySide6.QtCore import Signal, Slot
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QSizePolicy

from jdxi_editor.ui.common import JDXi, QWidget
from jdxi_editor.ui.widgets.combo_box import SearchableFilterableComboBox
from picoui.helpers import create_form_layout, create_header_row
from picoui.signals.signals_blocked import blocked_signals
from picoui.widget.helper import (
    create_combo_row,
    create_line_edit,
    create_row_with_widgets,
)


class InstrumentPresetComboBox(SearchableFilterableComboBox):
    """
    A reusable combo box widget with search, category, and bank filtering.

    Maintains proper value mapping when filtered, ensuring MIDI commands
    are sent correctly regardless of filter state.

    Features:
    - Text search filtering
    - Category/group filtering
    - Bank filtering (optional)
    - Unfilterable mode (show all items)
    - Proper value mapping for MIDI commands
    """

    def __init__(
        self,
        label: str,
        options: List[str],
        values: Optional[List[int]] = None,
        categories: Optional[List[str]] = None,
        category_filter_func: Optional[Callable[[str, str], bool]] = None,
        banks: Optional[List[str]] = None,
        bank_filter_func: Optional[Callable[[str, str], bool]] = None,
        show_label: bool = True,
        show_search: bool = True,
        show_category: bool = True,
        show_bank: bool = False,
        search_placeholder: str = "Search...",
        category_label: str = "Category:",
        bank_label: str = "Bank:",
        search_label: str = "Search:",
        use_analog_style: bool = False,
        parent: Optional[QWidget] = None,
    ):
        """
        Initialize the SearchableFilterableComboBox.

        :param label: Label text for the combo box
        :param options: Full list of option strings to digital
        :param values: Full list of corresponding integer values (if None, uses indices)
        :param categories: List of category strings for filtering (optional)
        :param category_filter_func: Function to determine if an option matches a category.
                                    Signature: (option: str, category: str) -> bool
                                    If None, uses simple substring matching
        :param banks: List of bank strings for filtering (optional)
        :param bank_filter_func: Function to determine if an option matches a bank.
                                Signature: (option: str, bank: str) -> bool
                                If None, uses simple substring matching
        :param show_label: Whether to show the main label
        :param show_search: Whether to show the search box
        :param show_category: Whether to show the category selector
        :param show_bank: Whether to show the bank selector
        :param search_placeholder: Placeholder text for search box
        :param category_label: Label text for category selector
        :param bank_label: Label text for bank selector
        :param search_label: Label text for search box
        :param use_analog_style: If True, use blue (analog) accent for search QLineEdit
        :param parent: Parent widget
        """
        super().__init__(parent=parent,
                         label=label,
                         options=options,
                         values=values,
                         categories=categories,
                         category_filter_func=category_filter_func,
                         banks=banks,
                         bank_filter_func=bank_filter_func,
                         show_label=show_label,
                         show_search=show_search,
                         show_category=show_category,
                         show_bank=show_bank,
                         search_placeholder=search_placeholder,
                         category_label=category_label,
                         bank_label=bank_label,
                         search_label=search_label,
                         use_analog_style=use_analog_style)

    def set_value_named(self, name: str) -> None:
        """
        Set the Combo's value to the preset
        named *name*, the tone the synth reported. Without a match (an edited
        or user tone) the BANK/PC line is cleared rather than describing
        another sound. Nothing is sent to the synth.

        :param name: str tone name read from the synth
        """
        target = name.strip().casefold()
        for option, value in zip(self.options, self.values):
            # Options read "001 - TR-909 Kit 1"
            preset_name = option.split(" - ", 1)[-1].strip().casefold()
            if preset_name == target:
                self.setValue(value)  # signals blocked: selects, does not load
