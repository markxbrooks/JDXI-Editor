"""A class attribute computed on first access."""


class cached_attr:
    """Build the attribute once, then return the same value."""

    def __init__(self, builder):
        self.builder = builder
        self.value = None
        self.ready = False

    def __get__(self, instance, owner):
        if not self.ready:
            self.value = self.builder()
            self.ready = True
        return self.value
