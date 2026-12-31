class LauncherError(Exception):
    """Something the user has to fix; `code` is the exit code of the contract."""

    def __init__(self, message: str, code: int = 2):
        super().__init__(message)
        self.code = code
