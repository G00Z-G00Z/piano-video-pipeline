from pathlib import Path


class ConfigError(Exception):
    """A setting, argument, narration card or input file is wrong; the message is shown to the user."""


class MissingFile(ConfigError):
    """A file the settings name is not there."""

    def __init__(self, message: str, path: Path):
        super().__init__(message)
        self.path = path
