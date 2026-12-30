"""Which fonts libass can find."""

from piano_video.adapters import process


def is_installed(font: str) -> bool:
    """Matches family and full names; without fontconfig nothing can be told, so True."""
    try:
        listed = process.run(["fc-list", ":", "family", "fullname"]).stdout.decode(errors="replace")
    except RuntimeError:
        return True
    names = (name for line in listed.splitlines() for part in line.split(":") for name in part.split(","))
    return font.casefold() in {name.strip().removeprefix("fullname=").casefold() for name in names}
