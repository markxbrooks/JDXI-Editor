That’s a strong starting point—and the repository already has part of the foundation. `tests/test_instrument_image.py` exercises the real SynthEditor image-resolution methods against files on disk, but it uses selected, hard-coded preset labels rather than walking the complete preset lists.

I’d extend it into an image-usage audit:

1. Get the built-in JD-Xi Analog, Digital, and Drum presets from the project’s actual preset data.

2. Get SoundFont presets through `get_preset_list_for_synth_type`, using a small, fixed SF2 fixture rather than a developer’s personal SoundFont or settings.

3. Feed every label through the real image-resolution code, recording which resource file was actually selected and whether resolution fell back to the default.

4. Report assets not selected by any preset as candidates for review, not automatically unused. Some resources may still be needed by documentation, packaging, icons, or other runtime paths.

That would give you a reproducible used-versus-unmatched report and catch missing artwork across both preset sources. Keep the two sources separate in the report: a SoundFont preset list may resolve many labels to generic images, so that does not necessarily mean every JD-Xi-specific image is unused.

One caveat: this test would audit image use by these preset lists; it would not prove that an unmatched file is safe to remove from the whole repository. Code-search results can also be incomplete. View more code-search results in GitHub.