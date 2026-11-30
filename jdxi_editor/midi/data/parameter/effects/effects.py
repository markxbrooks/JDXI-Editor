"""
EffectParameter Module
=======================

This module defines the `EffectParameter` class, which manages effect-related parameters
for JD-Xi patch data. It provides functionality to retrieve parameter addresses, convert
values between digital and MIDI formats, and categorize parameters based on effect types.

Classes
--------

.. class:: EffectParameter(address: int, min_val: int, max_val: int, display_min: Optional[int] = None, display_max: Optional[int] = None)

   Represents an effect parameter with an address, value range, and optional digital range.

   **Methods:**

   .. method:: get_display_value() -> Tuple[int, int]

      Returns the digital range for the parameter.

   .. method:: get_address_by_name(name: str) -> Optional[int]

      Looks up an effect parameter address by its name.

   .. method:: get_by_address(address: int) -> Optional[EffectParameter]

      Retrieves an effect parameter by its address.

   .. method:: get_by_name(name: str) -> Optional[EffectParameter]

      Retrieves an effect parameter by its name.

   .. method:: convert_to_midi(display_value: int) -> int

      Converts a digital value to a corresponding MIDI value.

   .. method:: get_midi_value(param_name: str, value: int) -> Optional[int]

      Returns the MIDI value for an effect parameter given its name and digital value.

   .. method:: get_common_param_by_name(name: str) -> Optional[EffectCommonParameter]

      Categorizes an effect parameter into a common effect type.

Constants
---------

This class defines various constants representing effect parameters, such as:

- **EFX1_TYPE**
- **EFX1_LEVEL**
- **DELAY_LEVEL**
- **REVERB_LEVEL**

Each parameter is defined as a tuple containing:

- Address (int)
- Minimum value (int)
- Maximum value (int)
- Display minimum value (Optional[int])
- Display maximum value (Optional[int])

Usage Example
-------------

.. code-block:: python

   param = EffectParameter.get_by_name("EFX1_LEVEL")
   if param:
       midi_value = param.convert_to_midi(64)
       print(f"MIDI Value: {midi_value}")

Function	Address	Value Type	Description
EFX2 Type	00 00	0–5 or 0–8	Sets effect type (e.g., Thru, Distortion, Fuzz)
EFX2 Level	00 01	0–127	Overall effect output
EFX2 Delay Send Level	00 02	0–127	Send to Delay effect
EFX2 Reverb Send Level	00 03	0–127	Send to Reverb effect
EFX2 Parameter 1	00 11	Signed 4-byte int	Meaning depends on EFX2 Type
EFX2 Parameter 2	00 15	Signed 4-byte int	As above
...	...	...	Up to Param 32 at 01 0D
Example for Distortion (EFX2_TYPE = 01)
Param #	Address	Meaning
Param 1	00 11	Drive
Param 2	00 15	Presence
Param 3	00 19	(possibly unused or Level)


"""

from typing import Optional, Tuple

from jdxi_editor.midi.data.parameter.effects.common import AddressParameterEffectCommon
from jdxi_editor.midi.parameter.spec import ParameterSpec
from picomidi.constant import Midi
from picomidi.sysex.parameter.address import AddressParameter


class Effect1Param(AddressParameter):
    """Effect parameters with address and value range"""

    def __init__(
        self,
        address: int,
        min_val: int,
        max_val: int,
        display_min: Optional[int] = None,
        display_max: Optional[int] = None,
        tooltip: Optional[str] = None,
        display_name: Optional[str] = None,
        options: Optional[list] = None,
        values: Optional[list] = None,
    ):
        super().__init__(address, min_val, max_val)
        self.display_min = display_min if display_min is not None else min_val
        self.display_max = display_max if display_max is not None else max_val
        self.tooltip = tooltip
        self._display_name = display_name
        self.options = options
        self.values = values

    def get_display_value(self) -> Tuple[int, int]:
        """
        Get the digital range for the parameter

        :return: Tuple[int, int] The digital range
        """
        return self.display_min, self.display_max

    # EFX1 Parameters
    EFX1_TYPE = ParameterSpec(
        0x00,
        0,
        4,
        0,
        4,
        "Selects the type of effect to be applied:\n00: Thru\n01: Distortion\n02: Fuzz\n03: Compressor\n04: Bit Crusher ",
        "Effect 1 Type",
    )
    EFX1_LEVEL = ParameterSpec(
        0x01, 0, 127, description="Sets the level of the effect."
    )
    EFX1_DELAY_SEND_LEVEL = ParameterSpec(
        0x02,
        0,
        127,
        description="Depth of delay applied to the sound from effect 1.",
        display_name="EFX1 Delay Send Level (0-127)",
    )
    EFX1_REVERB_SEND_LEVEL = ParameterSpec(
        0x03,
        0,
        127,
        description="Depth of reverb applied to the sound from effect 1.",
        display_name="EFX1 Reverb Send Level (0-127)",
    )
    EFX1_OUTPUT_ASSIGN = ParameterSpec(
        0x04,
        0,
        1,
        0,
        1,
        "Selects the output destination for the sound from effect 1.\nDIR: Output to the Output jacks.\nEFX2: Output to Effect 2.\nIf you want to use EFX1 and EFX2 separately for each part, set this parameter to DIR. For details, refer to the effect block diagram.",
        "Output Assign",
    )
    EFX1_PARAM_1 = ParameterSpec(
        0x11,
        32768,
        32895,
        0,
        127,
        "Sets the first parameter of the effect.",
        "EFX1 Parameter",
    )
    EFX1_PARAM_1_BITCRUSHER_LEVEL = ParameterSpec(
        0x11, 32768, 32895, 0, 127, "Sets the output volume.", "Level"
    )
    EFX1_PARAM_1_FUZZ_LEVEL = ParameterSpec(
        0x11, 32768, 32895, 0, 127, "Adjusts the volume.", "Fuzz Level"
    )
    EFX1_PARAM_1_DISTORTION_LEVEL = ParameterSpec(
        0x11, 32768, 32895, 0, 127, "Adjusts the volume.", "Distortion Level"
    )
    EFX1_PARAM_1_COMPRESSOR_THRESHOLD = ParameterSpec(
        0x11,
        32768,
        32895,
        0,
        127,
        "Level at which compression is applied",
        "Compressor Threshold",
    )
    EFX1_PARAM_2 = ParameterSpec(
        0x15,
        32767,
        32894,
        0,
        127,
        "Sets the second parameter of the effect.",
        "EFX2 parameter",
    )
    EFX1_PARAM_2_BITCRUSHER_RATE = ParameterSpec(
        0x15, 32767, 32894, 0, 127, "Adjusts the sampling frequency.", "Bitcrusher rate"
    )
    EFX1_PARAM_2_FUZZ_DRIVE = ParameterSpec(
        0x15,
        32767,
        32894,
        0,
        127,
        "Sets the second parameter of the effect.",
        "Fuzz Drive",
    )
    EFX1_PARAM_2_DISTORTION_DRIVE = ParameterSpec(
        0x15,
        32768,
        32895,
        0,
        127,
        "Adjusts the depth of distortion",
        "Distortion Drive",
    )
    EFX1_PARAM_2_COMPRESSOR_RATIO = ParameterSpec(
        0x15, 32768, 32887, 0, 19, "Compression ratio", "Compression ratio"
    )
    EFX1_PARAM_3 = ParameterSpec(
        0x19, 32768, 32895, 0, 127, "EFX3 parameter", "EFX3 parameter"
    )
    EFX1_PARAM_3_BITCRUSHER_DEPTH = ParameterSpec(
        0x19, 32768, 32895, 0, 127, "Bitcrusher Depth", "Bitcrusher Depth"
    )
    EFX1_PARAM_3_DISTORTION_TYPE = ParameterSpec(
        0x19, 32822, 32827, 0, 5, "Distortion Type", "Distortion Type"
    )  # 32822 = 08 00 03 06
    EFX1_PARAM_3_FUZZ_TYPE = ParameterSpec(
        0x19, 32822, 32827, 0, 5, "Fuzz Type", "Fuzz Type"
    )  # 32822 = 08 00 03 06
    EFX1_PARAM_3_COMPRESSOR_ATTACK = ParameterSpec(
        0x19, 32822, 32854, 0, 32, "Attack time (ms)", "Attack time (ms)"
    )  # 32822 = 08 00 03 06
    EFX1_PARAM_4 = ParameterSpec(
        0x1D, 32768, 32895, 0, 127, "EFX1 Param 4", "EFX1 Param 4"
    )
    EFX1_PARAM_4_BITCRUSHER_FILTER = ParameterSpec(
        0x1D,
        32768,
        32895,
        0,
        127,
        "Adjusts the filter depth",
        "Bitcrusher depth",
    )
    EFX1_PARAM_4_COMPRESSOR_RELEASE = ParameterSpec(
        0x1D, 32822, 32854, 0, 32, "Release time (ms)", "Compressor Release Tome"
    )
    EFX1_PARAM_5 = ParameterSpec(
        0x21, 32768, 32895, 0, 127, "EFX1 param 5", "EFX1 Param 5"
    )
    EFX1_PARAM_5_COMPRESSOR_LEVEL = ParameterSpec(
        0x21, 32768, 32895, 0, 127, "Adjusts the volume.", "Compressor Level"
    )
    EFX1_PARAM_6 = ParameterSpec(
        0x25, 32768, 32895, 0, 127, "EFX1 param 6", "EFX1 Param 6"
    )
    EFX1_PARAM_6_COMPRESSOR_SIDE_CHAIN = ParameterSpec(
        0x25,
        32768,
        32869,
        0,
        1,
        "Compressor side chain on/off.",
        "Side Chain",
    )
    EFX1_PARAM_7 = ParameterSpec(
        0x29, 32768, 32895, 0, 127, "EFX1 param 7", "EFX1 Param 7"
    )
    EFX1_PARAM_7_COMPRESSOR_SIDE_LEVEL = ParameterSpec(
        0x29,
        32768,
        32895,
        0,
        127,
        "Side level which to be applied",
        "Compressor Side level",
    )
    EFX1_PARAM_8 = ParameterSpec(
        0x2D, 32768, 32895, 0, 127, "EFX1 param 8", "EFX1 Param 8"
    )
    EFX1_PARAM_8_COMPRESSOR_SIDE_NOTE = ParameterSpec(
        0x2D,
        32768,
        32895,
        0,
        127,
        "Side note to be applied",
        "Compressor Side note",
    )
    EFX1_PARAM_9 = ParameterSpec(
        0x31, 32768, 32895, 0, 127, "EFX1 param 9", "EFX1 Param 9"
    )
    EFX1_PARAM_9_COMPRESSOR_SIDE_TIME = ParameterSpec(
        0x31,
        32768,
        32895,
        0,
        127,
        "Side time to be applied",
        "Compressor Side time",
    )
    EFX1_PARAM_10 = ParameterSpec(
        0x35, 32768, 32895, 0, 127, "EFX1 param 10", "EFX1 Param 10"
    )
    EFX1_PARAM_10_COMPRESSOR_SIDE_RELEASE = ParameterSpec(
        0x35,
        32768,
        32895,
        0,
        127,
        "Side release to be applied",
        "Compressor Side release",
    )
    EFX1_PARAM_11 = ParameterSpec(
        0x39, 32768, 32895, 0, 127, "EFX1 param 11", "EFX1 Param 11"
    )
    EFX1_PARAM_11_COMPRESSOR_SIDE_SYNC = ParameterSpec(
        0x39,
        32768,
        32869,
        0,
        1,
        "Compressor side sync on/off.",
        "Side Sync",
    )
    EFX1_PARAM_12 = ParameterSpec(0x3D, 32768, 32895, 0, 127)
    EFX1_PARAM_13 = ParameterSpec(0x41, 32768, 32895, 0, 127)
    EFX1_PARAM_14 = ParameterSpec(0x45, 32768, 32895, 0, 127)
    EFX1_PARAM_15 = ParameterSpec(0x49, 32768, 32895, 0, 127)
    EFX1_PARAM_16 = ParameterSpec(0x4D, 32768, 32895, 0, 127)
    EFX1_PARAM_32 = ParameterSpec(
        0x1D,
        32768,
        32895,
        0,
        127,
        "Sets the third parameter of the effect.",
    )
    EFX1_PARAM_32_DISTORTION_PRESENCE = ParameterSpec(
        0x1D,
        32768,
        32895,
        0,
        127,
        "Character of the distortion's ultra-high frequencies",
        "Distortion Presence",
    )
    EFX1_PARAM_32_FUZZ_PRESENCE = ParameterSpec(
        0x1D,
        32768,
        32895,
        0,
        127,
        "Character of the fuzz's ultra-high frequencies",
        "Fuzz Presence",
    )

    @classmethod
    def get_address_by_name(cls, name: str) -> Optional[int]:
        """Look up an effect parameter address by its name
        :param name: str The parameter name
        :return: Optional[int] The address
        """
        member = cls.__members__.get(name, None)
        return member.value[0] if member else None

    @classmethod
    def get_by_address(cls, address: int) -> Optional[object]:
        """Look up an effect parameter by its address
        :param address: int The address
        :return: Optional[object] The parameter
        """
        for param in cls:
            if isinstance(param.value, tuple) and param.value[0] == address:
                return param
        return None  # Return None if no match is found

    @classmethod
    def get_by_name(cls, name: str) -> Optional[object]:
        """Look up an effect parameter by its name
        :param name: str The parameter name
        :return: Optional[object] The parameter
        """
        return cls.__members__.get(name, None)

    def convert_to_midi(self, display_value: int) -> int:
        """Convert from digital value to MIDI value
        :param display_value: int The digital value
        :return: int The MIDI value
        """
        # Handle special cases first
        if self in [
            Effect1Param.EFX1_TYPE,
            Effect1Param.EFX1_LEVEL,
            Effect1Param.EFX1_REVERB_SEND_LEVEL,
            Effect1Param.EFX1_DELAY_SEND_LEVEL,
            Effect1Param.EFX1_OUTPUT_ASSIGN,
        ]:
            return display_value  # Already 0–127 or boolean-style
        else:
            return (
                display_value + Midi.value.min.SIGNED_SIXTEEN_BIT
            )  # Convert to unsigned 16 bit

    convert_from_display = convert_to_midi

    def convert_from_midi(self, midi_value: int) -> int:
        """Convert from MIDI value to digital value (inverse of convert_to_midi)
        :param midi_value: int The MIDI value (4-byte parameters: 32768 + value)
        :return: int The digital value
        """
        if self.get_nibbled_size() == 4:
            return midi_value - Midi.value.min.SIGNED_SIXTEEN_BIT
        return midi_value

    @staticmethod
    def get_midi_value(param_name: str, value: int) -> Optional[int]:
        """
        Get the MIDI value for address parameter by name and value.

        :param param_name: str The parameter name
        :param value: int The value
        :return: Optional[int] The MIDI value
        """
        param = Effect1Param.get_by_name(param_name)
        if param:
            return param.convert_to_midi(value)
        return None

    @classmethod
    def get_common_param_by_name(
        cls, name: str
    ) -> Optional[AddressParameterEffectCommon]:
        """
        Look up an effect parameter's category using address dictionary mapping

        :param name: str The parameter name
        :return: Optional[AddressParameterEffectCommon] The category
        """
        param_mapping = {
            AddressParameterEffectCommon.PROGRAM_EFFECT_1: {
                "EFX1_TYPE",
                "EFX1_LEVEL",
                "EFX1_DELAY_SEND_LEVEL",
                "EFX1_REVERB_SEND_LEVEL",
                "EFX1_OUTPUT_ASSIGN",
                "EFX1_PARAM_1",
                "EFX1_PARAM_2",
                "EFX1_PARAM_32",
            },
        }

        for category, parameters in param_mapping.items():
            if name in parameters:
                return category

        return None  # Return None if no match is found


class Effect2Param(AddressParameter):
    """Effect parameters with address and value range"""

    def __init__(
        self,
        address: int,
        min_val: int,
        max_val: int,
        display_min: Optional[int] = None,
        display_max: Optional[int] = None,
        tooltip: Optional[str] = None,
        display_name: Optional[str] = None,
    ):
        super().__init__(address, min_val, max_val)
        self.display_min = display_min if display_min is not None else min_val
        self.display_max = display_max if display_max is not None else max_val
        self.tooltip = tooltip
        self._display_name = display_name

    def get_display_value(self) -> Tuple[int, int]:
        """
        Get the digital range for the parameter

        :return: Tuple[int, int] The digital range
        """
        return self.display_min, self.display_max

    # EFX2 Parameters
    EFX2_TYPE = ParameterSpec(0x00, 0, 8, 0, 8, "Effect Type", "Effect Type")
    EFX2_LEVEL = ParameterSpec(
        0x01, 0, 127, 0, 127, "EFX2 Level (0-127)", "Effect Level"
    )
    EFX2_DELAY_SEND_LEVEL = ParameterSpec(
        0x02,
        0,
        127,
        description="EFX2 Delay Send Level (0-127)",
        display_name="EFX2 Delay Send Level (0-127)",
    )
    EFX2_REVERB_SEND_LEVEL = ParameterSpec(
        0x03,
        0,
        127,
        description="EFX2 Reverb Send Level (0-127)",
        display_name="EFX2 Reverb Send Level (0-127)",
    )
    EFX2_PARAM_1 = ParameterSpec(0x11, 32768, 32895, 0, 127)
    EFX2_PARAM_1_FLANGER_RATE_NOTE_SWITCH = ParameterSpec(
        0x11,
        32768,
        32869,
        0,
        1,
        "[Rate] / [Note] Switch",
    )
    EFX2_PARAM_1_PHASER_RATE_NOTE_SWITCH = ParameterSpec(
        0x11,
        32768,
        32869,
        0,
        1,
        "Phaser rate as a speed or a note value",
        "Rate/Note",
    )
    EFX2_PARAM_2 = ParameterSpec(0x15, 32768, 32895, 0, 127)
    EFX2_PARAM_2_FLANGER_RATE = ParameterSpec(
        0x15, 32768, 32895, 0, 127, "Frequency of modulation"
    )
    EFX2_PARAM_2_PHASER_RATE = ParameterSpec(
        0x15, 32768, 32895, 0, 127, "Speed the phaser sweeps at", "Phaser Rate"
    )
    EFX2_PARAM_3 = ParameterSpec(0x19, 32768, 32895, 0, 127)
    EFX2_PARAM_3_FLANGER_NOTE = ParameterSpec(
        0x19, 32768, 32789, 0, 21, "Flanger sweep as a note value", "Flanger Note"
    )
    EFX2_PARAM_3_PHASER_NOTE = ParameterSpec(
        0x19, 32768, 32789, 0, 21, "Phaser sweep as a note value", "Phaser Note"
    )
    EFX2_PARAM_4 = ParameterSpec(0x1D, 32768, 32895, 0, 127)
    EFX2_PARAM_4_FLANGER_DEPTH = ParameterSpec(
        0x1D, 32768, 32895, 0, 127, "Depth of modulation"
    )
    EFX2_PARAM_4_PHASER_DEPTH = ParameterSpec(
        0x1D, 32768, 32895, 0, 127, "How far the phaser sweeps", "Phaser Depth"
    )
    EFX2_PARAM_5 = ParameterSpec(0x21, 32768, 32895, 0, 127)
    EFX2_PARAM_5_FLANGER_FEEDBACK = ParameterSpec(
        0x21,
        32768,
        32895,
        0,
        127,
        "Proportion of the flanger sound that is returned to the input",
    )
    EFX2_PARAM_5_PHASER_CENTER_FREQ = ParameterSpec(
        0x21,
        32768,
        32895,
        0,
        127,
        "Emphasis around the notches the phaser sweeps",
        "Resonance",
    )
    # The Phaser's own members. They share the Flanger's addresses -- one
    # slot means a different thing for each type -- but must be distinct
    # values, or Python makes them aliases of the Flanger's and the Phaser's
    # controls never reach the registry that incoming SysEx is applied to.
    EFX2_PARAM_6_PHASER_MANUAL = ParameterSpec(
        0x25, 32768, 32895, 0, 127, "Centre of the phaser's sweep.", "Phaser Manual"
    )
    EFX2_PARAM_7_PHASER_LEVEL = ParameterSpec(
        0x29, 32768, 32895, 0, 127, "Output volume of the phaser.", "Phaser Level"
    )
    # Ring Mod, slots 1-4
    EFX2_PARAM_1_RING_MOD_FREQUENCY = ParameterSpec(
        0x11,
        32768,
        32895,
        0,
        127,
        "Frequency the signal is multiplied by.",
        "Frequency",
    )
    EFX2_PARAM_2_RING_MOD_SENS = ParameterSpec(
        0x15,
        32768,
        32895,
        0,
        127,
        "How far the input moves the frequency.",
        "Sensitivity",
    )
    EFX2_PARAM_3_RING_MOD_BALANCE = ParameterSpec(
        0x19, 32768, 32868, 0, 100, "Dry against ring-modulated signal.", "Balance"
    )
    EFX2_PARAM_4_RING_MOD_LEVEL = ParameterSpec(
        0x1D,
        32768,
        32895,
        0,
        127,
        "Output volume of the ring modulator.",
        "Ring Mod Level",
    )
    # Slicer, slots 1-5
    EFX2_PARAM_1_SLICER_TIMING_PATTERN = ParameterSpec(
        0x11, 32768, 32783, 0, 15, "Which pattern the slicer cuts to.", "Timing Pattern"
    )
    EFX2_PARAM_2_SLICER_RATE = ParameterSpec(
        0x15, 32768, 32789, 0, 21, "Length of one step of the pattern.", "Slicer Rate"
    )
    EFX2_PARAM_3_SLICER_ATTACK = ParameterSpec(
        0x19, 32768, 32895, 0, 127, "How sharply each step begins.", "Attack Time"
    )
    EFX2_PARAM_4_SLICER_TRIGGER_LEVEL = ParameterSpec(
        0x1D,
        32768,
        32895,
        0,
        127,
        "Level a note must reach to restart the pattern.",
        "Trigger Level",
    )
    EFX2_PARAM_5_SLICER_LEVEL = ParameterSpec(
        0x21, 32768, 32895, 0, 127, "Output volume of the slicer.", "Slicer Level"
    )
    EFX2_PARAM_6 = ParameterSpec(0x25, 32768, 32895, 0, 127)
    EFX2_PARAM_6_FLANGER_MANUAL = ParameterSpec(
        0x25,
        32768,
        32895,
        0,
        127,
        "Adjusts the basic frequency from which the sound will be modulated.",
    )
    EFX2_PARAM_7 = ParameterSpec(0x29, 32768, 32895, 0, 127)
    EFX2_PARAM_7_FLANGER_DRY_WET = ParameterSpec(
        0x29,
        32768,
        32895,
        0,
        127,
        "Volume balance between the direct sound (D) and the effect sound (W)",
    )
    EFX2_PARAM_8 = ParameterSpec(0x2D, 32768, 32895, 0, 127)
    EFX2_PARAM_8_FLANGER_LEVEL = ParameterSpec(
        0x2D, 32768, 32895, 0, 127, "Output volume"
    )
    EFX2_PARAM_9 = ParameterSpec(0x31, 32768, 32895, 0, 127)
    EFX2_PARAM_10 = ParameterSpec(0x35, 32768, 32895, 0, 127)
    EFX2_PARAM_11 = ParameterSpec(0x39, 32768, 32895, 0, 127)
    EFX2_PARAM_12 = ParameterSpec(0x3D, 32768, 32895, 0, 127)
    EFX2_PARAM_13 = ParameterSpec(0x41, 32768, 32895, 0, 127)
    EFX2_PARAM_14 = ParameterSpec(0x45, 32768, 32895, 0, 127)
    EFX2_PARAM_15 = ParameterSpec(0x49, 32768, 32895, 0, 127)
    EFX2_PARAM_16 = ParameterSpec(0x4D, 32768, 32895, 0, 127)
    EFX2_PARAM_17 = ParameterSpec(0x51, 32768, 32895, 0, 127)
    EFX2_PARAM_18 = ParameterSpec(0x55, 32768, 32895, 0, 127)
    EFX2_PARAM_19 = ParameterSpec(0x59, 32768, 32895, 0, 127)
    EFX2_PARAM_20 = ParameterSpec(0x5D, 32768, 32895, 0, 127)
    EFX2_PARAM_21 = ParameterSpec(0x61, 32768, 32895, 0, 127)
    EFX2_PARAM_22 = ParameterSpec(0x65, 32768, 32895, 0, 127)
    EFX2_PARAM_23 = ParameterSpec(0x69, 32768, 32895, 0, 127)
    EFX2_PARAM_24 = ParameterSpec(0x6D, 32768, 32895, 0, 127)
    EFX2_PARAM_25 = ParameterSpec(0x71, 32768, 32895, 0, 127)
    EFX2_PARAM_32 = ParameterSpec(0x0D, 32768, 32895, 0, 127)

    @classmethod
    def get_address_by_name(cls, name: str) -> Optional[int]:
        """Look up an effect parameter address by its name
        :param name: str The parameter name
        :return: Optional[int] The address
        """
        member = cls.__members__.get(name, None)
        return member.value[0] if member else None

    @classmethod
    def get_by_address(cls, address: int) -> Optional[object]:
        """Look up an effect parameter by its address
        :param address: int The address
        :return: Optional[object] The parameter
        """
        for param in cls:
            if isinstance(param.value, tuple) and param.value[0] == address:
                return param
        return None  # Return None if no match is found

    @classmethod
    def get_by_name(cls, name: str) -> Optional[object]:
        """Look up an effect parameter by its name
        :param name: str The parameter name
        :return: Optional[object] The parameter
        """
        return cls.__members__.get(name, None)

    def convert_to_midi_old(self, display_value: int) -> int:
        """Convert from digital value to MIDI value
        :param display_value: int The digital value
        :return: int The MIDI value
        """
        # Handle special bipolar cases first
        if self == Effect2Param.EFX2_PARAM_1:
            return display_value + 32768  #
        elif self == Effect2Param.EFX2_PARAM_2:
            return display_value + 32768  #
        elif self == Effect2Param.EFX2_PARAM_32:
            return display_value + 32768  #
        else:
            return display_value

    def convert_to_midi(self, display_value: int) -> int:
        """Convert from digital value to MIDI value
        :param display_value: int The digital value
        :return: int The MIDI value
        """
        # Handle special bipolar cases first
        if self in [
            Effect2Param.EFX2_TYPE,
            Effect2Param.EFX2_LEVEL,
            Effect2Param.EFX2_REVERB_SEND_LEVEL,
            Effect2Param.EFX2_DELAY_SEND_LEVEL,
        ]:
            return display_value  # Already 0–127 or boolean-style
        else:
            return (
                display_value + Midi.value.min.SIGNED_SIXTEEN_BIT
            )  # Convert to unsigned 16 bit

    convert_from_display = convert_to_midi

    def convert_from_midi(self, midi_value: int) -> int:
        """Convert from MIDI value to digital value (inverse of convert_to_midi)
        :param midi_value: int The MIDI value (4-byte parameters: 32768 + value)
        :return: int The digital value
        """
        if self.get_nibbled_size() == 4:
            return midi_value - Midi.value.min.SIGNED_SIXTEEN_BIT
        return midi_value

    @staticmethod
    def get_midi_value(param_name: str, value: int) -> Optional[int]:
        """
        Get the MIDI value for address parameter by name and value.

        :param param_name: str The parameter name
        :param value: int The value
        :return: Optional[int] The MIDI value
        """
        param = ReverbParam.get_by_name(param_name)
        if param:
            return param.convert_to_midi(value)
        return None

    @classmethod
    def get_common_param_by_name(
        cls, name: str
    ) -> Optional[AddressParameterEffectCommon]:
        """
        Look up an effect parameter's category using address dictionary mapping

        :param name: str The parameter name
        :return: Optional[AddressParameterEffectCommon] The category
        """
        param_mapping = {
            AddressParameterEffectCommon.PROGRAM_EFFECT_2: {
                "EFX2_TYPE",
                "EFX2_LEVEL",
                "EFX2_DELAY_SEND_LEVEL",
                "EFX2_REVERB_SEND_LEVEL",
                "EFX2_PARAM_1",
                "EFX2_PARAM_2",
            },
        }

        for category, parameters in param_mapping.items():
            if name in parameters:
                return category

        return None  # Return None if no match is found


class DelayParam(AddressParameter):
    """Effect parameters with address and value range"""

    def __init__(
        self,
        address: int,
        min_val: int,
        max_val: int,
        display_min: Optional[int] = None,
        display_max: Optional[int] = None,
        tooltip: Optional[str] = None,
        display_name: Optional[str] = None,
    ):
        super().__init__(address, min_val, max_val)
        self.display_min = display_min if display_min is not None else min_val
        self.display_max = display_max if display_max is not None else max_val

        self.tooltip = tooltip
        self._display_name = display_name

    def get_display_value(self) -> Tuple[int, int]:
        """
        Get the digital range for the parameter

        :return: Tuple[int, int] The digital range
        """
        return self.display_min, self.display_max

    @property
    def display_name(self) -> str:
        """Get digital name for the parameter (from ParameterSpec or fallback)."""
        if getattr(self, "_display_name", None) is not None:
            return self._display_name
        return self.name.replace("_", " ").title()

    # Delay Parameters (addresses per Roland JD-Xi Parameter Guide)
    DELAY_ON_OFF = ParameterSpec(
        0x00,
        0,
        1,
        0,
        1,
        "Delay effect on/off.",
        "Delay On/Off",
    )
    DELAY_LEVEL = ParameterSpec(
        0x01, 0, 127, 0, 127, "Sets the level of the delay effect."
    )
    DELAY_REVERB_SEND_LEVEL = ParameterSpec(
        0x03,
        0,
        127,
        description="Depth of reverb applied to the sound from delay.",
    )
    DELAY_TYPE = ParameterSpec(
        0x04,
        32768,
        32869,
        0,
        1,
        "Delay type: SINGLE or PAN.",
        "Delay Type",
    )
    DELAY_TIME_NOTE_MODE = ParameterSpec(
        0x08,
        32768,
        32869,
        0,
        1,
        "Time or Note mode for delay sync.",
        "Time/Note Mode",
    )
    DELAY_TIME_MS = ParameterSpec(
        0x0C,
        32768,
        35467,
        0,
        2600,
        "Delay time in milliseconds (0-2600).",
        "Time [ms]",
    )
    DELAY_NOTE = ParameterSpec(
        0x10,
        32768,
        32895,
        0,
        127,
        "Delay note for sync (uses flanger_notes / delay_notes).",
        "Note",
    )
    DELAY_TAP_TIME = ParameterSpec(
        0x14,
        32768,
        32868,
        0,
        100,
        "Tap time percentage (0-100).",
        "Tap Time [%]",
    )
    DELAY_FEEDBACK = ParameterSpec(
        0x18,
        32768,
        32866,
        0,
        98,
        "Delay feedback percentage (0-98).",
        "Feedback [%]",
    )
    DELAY_HF_DAMP = ParameterSpec(
        0x1C,
        32768,
        32895,
        0,
        17,
        "High-frequency damp (200Hz … BYPASS).",
        "HF Damp",
    )
    DELAY_EFFECT_LEVEL = ParameterSpec(
        0x20,
        32768,
        32895,
        0,
        127,
        "Delay level (Delay Parameter 8); the DELAY knob sets it.",
        "Effect Level",
    )
    DELAY_PARAM_24 = ParameterSpec(
        0x60,
        32768,
        32895,
        0,
        127,
        "Delay Parameter 24 (4-byte signed).",
    )

    @classmethod
    def get_address_by_name(cls, name: str) -> Optional[int]:
        """Look up an effect parameter address by its name
        :param name: str The parameter name
        :return: Optional[int] The address
        """
        member = cls.__members__.get(name, None)
        return member.value[0] if member else None

    @classmethod
    def get_by_address(cls, address: int) -> Optional[object]:
        """Look up an effect parameter by its address
        :param address: int The address
        :return: Optional[object] The parameter
        """
        for param in cls:
            if isinstance(param.value, tuple) and param.value[0] == address:
                return param
        return None  # Return None if no match is found

    @classmethod
    def get_by_name(cls, name: str) -> Optional[object]:
        """Look up an effect parameter by its name
        :param name: str The parameter name
        :return: Optional[object] The parameter
        """
        return cls.__members__.get(name, None)

    def convert_to_midi(self, display_value: int) -> int:
        """Convert from digital value to MIDI value
        :param display_value: int The digital value
        :return: int The MIDI value
        """
        if self in (
            DelayParam.DELAY_ON_OFF,
            DelayParam.DELAY_LEVEL,
            DelayParam.DELAY_REVERB_SEND_LEVEL,
        ):
            return display_value
        # DELAY_TYPE and DELAY_TIME_NOTE_MODE are 0/1 but use 4-byte encoding
        return display_value + Midi.value.min.SIGNED_SIXTEEN_BIT

    convert_from_display = convert_to_midi

    def convert_from_midi(self, midi_value: int) -> int:
        """Convert from MIDI value to digital value (inverse of convert_to_midi)
        :param midi_value: int The MIDI value (4-byte parameters: 32768 + value)
        :return: int The digital value
        """
        if self.get_nibbled_size() == 4:
            return midi_value - Midi.value.min.SIGNED_SIXTEEN_BIT
        return midi_value

    @staticmethod
    def get_midi_value(param_name: str, value: int) -> Optional[int]:
        """
        Get the MIDI value for address parameter by name and value.

        :param param_name: str The parameter name
        :param value: int The value
        :return: Optional[int] The MIDI value
        """
        param = DelayParam.get_by_name(param_name)
        if param:
            return param.convert_to_midi(value)
        return None

    @classmethod
    def get_common_param_by_name(
        cls, name: str
    ) -> Optional[AddressParameterEffectCommon]:
        """
        Look up an effect parameter's category using address dictionary mapping

        :param name: str The parameter name
        :return: Optional[AddressParameterEffectCommon] The category
        """
        param_mapping = {
            AddressParameterEffectCommon.PROGRAM_DELAY: {
                "DELAY_ON_OFF",
                "DELAY_LEVEL",
                "DELAY_REVERB_SEND_LEVEL",
                "DELAY_TYPE",
                "DELAY_TIME_NOTE_MODE",
                "DELAY_TIME_MS",
                "DELAY_NOTE",
                "DELAY_TAP_TIME",
                "DELAY_FEEDBACK",
                "DELAY_HF_DAMP",
                "DELAY_EFFECT_LEVEL",
                "DELAY_PARAM_24",
            },
        }

        for category, parameters in param_mapping.items():
            if name in parameters:
                return category

        return None  # Return None if no match is found


class ReverbParam(AddressParameter):
    """Effect parameters with address and value range"""

    def __init__(
        self,
        address: int,
        min_val: int,
        max_val: int,
        display_min: Optional[int] = None,
        display_max: Optional[int] = None,
        tooltip: Optional[str] = None,
        display_name: Optional[str] = None,
    ):
        super().__init__(address, min_val, max_val)
        self.display_min = display_min if display_min is not None else min_val
        self.display_max = display_max if display_max is not None else max_val
        self.tooltip = tooltip
        self._display_name = display_name

    def get_display_value(self) -> Tuple[int, int]:
        """
        Get the digital range for the parameter

        :return: Tuple[int, int] The digital range
        """
        return self.display_min, self.display_max

    @property
    def display_name(self) -> str:
        """Get digital name for the parameter (from ParameterSpec or fallback)."""
        if getattr(self, "_display_name", None) is not None:
            return self._display_name
        return self.name.replace("_", " ").title()

    # Reverb Parameters (addresses per Roland JD-Xi Parameter Guide)
    REVERB_ON_OFF = ParameterSpec(
        0x00,
        0,
        1,
        0,
        1,
        "Reverb effect on/off.",
        "Reverb On/Off",
    )
    REVERB_LEVEL = ParameterSpec(
        0x01, 0, 127, 0, 127, "Sets the level of the reverb effect."
    )
    REVERB_TYPE = ParameterSpec(
        0x03,
        32768,
        32873,
        0,
        5,
        "Reverb type (Room 1/2, Stage 1/2, Hall 1/2).",
        "Reverb Type",
    )
    REVERB_TIME = ParameterSpec(
        0x07,
        32768,
        32895,
        0,
        127,
        "Reverb time (0-127).",
        "Reverb Time",
    )
    REVERB_HF_DAMP = ParameterSpec(
        0x0B,
        32768,
        32895,
        0,
        17,
        "High-frequency damp (200Hz … BYPASS).",
        "HF Damp",
    )
    REVERB_EFFECT_LEVEL = ParameterSpec(
        0x0F,
        32768,
        32895,
        0,
        127,
        "Reverb level (Reverb Parameter 4); the REVERB knob sets it.",
        "Effect Level",
    )
    REVERB_PARAM_24 = ParameterSpec(
        0x5F,
        32768,
        32895,
        0,
        127,
        "Reverb Parameter 24 (4-byte signed).",
    )

    @classmethod
    def get_address_by_name(cls, name: str) -> Optional[int]:
        """Look up an effect parameter address by its name
        :param name: str The parameter name
        :return: Optional[int] The address
        """
        member = cls.__members__.get(name, None)
        return member.value[0] if member else None

    @classmethod
    def get_by_address(cls, address: int) -> Optional[object]:
        """Look up an effect parameter by its address
        :param address: int The address
        :return: Optional[object] The parameter
        """
        for param in cls:
            if isinstance(param.value, tuple) and param.value[0] == address:
                return param
        return None  # Return None if no match is found

    @classmethod
    def get_by_name(cls, name: str) -> Optional[object]:
        """Look up an effect parameter by its name
        :param name: str The parameter name
        :return: Optional[object] The parameter
        """
        return cls.__members__.get(name, None)

    def convert_to_midi(self, display_value: int) -> int:
        """Convert from digital value to MIDI value
        :param display_value: int The digital value
        :return: int The MIDI value
        """
        if self in (
            ReverbParam.REVERB_ON_OFF,
            ReverbParam.REVERB_LEVEL,
        ):
            return display_value
        return display_value + Midi.value.min.SIGNED_SIXTEEN_BIT

    convert_from_display = convert_to_midi

    def convert_from_midi(self, midi_value: int) -> int:
        """Convert from MIDI value to digital value (inverse of convert_to_midi)
        :param midi_value: int The MIDI value (4-byte parameters: 32768 + value)
        :return: int The digital value
        """
        if self.get_nibbled_size() == 4:
            return midi_value - Midi.value.min.SIGNED_SIXTEEN_BIT
        return midi_value

    @staticmethod
    def get_midi_value(param_name: str, value: int) -> Optional[int]:
        """
        Get the MIDI value for address parameter by name and value.

        :param param_name: str The parameter name
        :param value: int The value
        :return: Optional[int] The MIDI value
        """
        param = ReverbParam.get_by_name(param_name)
        if param:
            return param.convert_to_midi(value)
        return None

    @classmethod
    def get_common_param_by_name(
        cls, name: str
    ) -> Optional[AddressParameterEffectCommon]:
        """
        Look up an effect parameter's category using address dictionary mapping

        :param name: str The parameter name
        :return: Optional[AddressParameterEffectCommon] The category
        """
        param_mapping = {
            AddressParameterEffectCommon.PROGRAM_REVERB: {
                "REVERB_ON_OFF",
                "REVERB_LEVEL",
                "REVERB_TYPE",
                "REVERB_TIME",
                "REVERB_HF_DAMP",
                "REVERB_EFFECT_LEVEL",
                "REVERB_PARAM_24",
            },
        }

        for category, parameters in param_mapping.items():
            if name in parameters:
                return category

        return None  # Return None if no match is found
