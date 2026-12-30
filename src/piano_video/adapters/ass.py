"""Write the text of the video as an ASS subtitle file, which ffmpeg draws with libass."""

from pathlib import Path

from piano_video.domain.narration import FADE
from piano_video.domain.overlay import CARD_PADDING, CREDIT_TOP, CARD_MARGIN, Overlay
from piano_video.domain.settings import CardStyle, Style, TextStyle, VideoFormat

_FORMAT = (
    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
    "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
    "Alignment, MarginL, MarginR, MarginV, Encoding"
)


def ass_time(seconds: float) -> str:
    centiseconds = round(seconds * 100)
    minutes, centiseconds = divmod(centiseconds, 6000)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02d}:{centiseconds / 100:05.2f}"


def ass_color(color: str, opacity: float = 1.0) -> str:
    """"#rrggbb" as ASS writes it: &HAABBGGRR, where alpha 00 is opaque."""
    red, green, blue = color[1:3], color[3:5], color[5:7]
    return f"&H{round((1 - opacity) * 255):02X}{blue}{green}{red}".upper()


def _inline(color: str) -> str:
    return f"\\1c&H{ass_color(color)[4:]}&"


def escape(text: str) -> str:
    """User text as plain text: no override tags, no escapes, no new events."""
    text = " ".join(text.split())
    # a word joiner after a backslash keeps libass from reading \N, \n or \h
    return text.replace("\\", "\\⁠").replace("{", "\\{").replace("}", "\\}")


def _style(name, font, size, color, outline_color, back, border, outline, shadow, alignment) -> str:
    return (
        f"Style: {name},{font},{size},{color},{color},{outline_color},{back},0,0,0,0,100,100,0,0,"
        f"{border},{outline},{shadow},{alignment},0,0,0,1"
    )


def _event(start, end, style, text, left=0, right=0, vertical=0) -> str:
    return f"Dialogue: 0,{ass_time(start)},{ass_time(end)},{style},,{left},{right},{vertical},,{text}"


def build_ass(overlay: Overlay, video: VideoFormat, text: TextStyle, card: CardStyle) -> str:
    unit = video.height / 1080

    def px(value: float) -> int:
        return max(1, round(value * unit))

    ink, shade = ass_color(text.color), ass_color("#000000", 0.6)
    box = ass_color(card.box_color, card.box_opacity)
    styles = [
        _style("Title", text.font, px(text.title_size), ink, shade, shade, 1, px(2), px(2), 8),
        _style("Credit", text.font, px(text.credit_size), ink, shade, shade, 1, px(1.5), px(1), 9),
        # BorderStyle 4: one box behind all the lines, Shadow is its padding
        _style("Card", text.font, px(card.es_size), ink, ass_color("#000000", 0.0), box, 4, 0, px(CARD_PADDING), 7),
    ]

    events = []
    title = overlay.title
    words = f"{escape(title.title)}\\N{{\\fs{px(text.composer_size)}{_inline(text.accent)}}}{escape(title.composer)}"
    if title.pianist:
        words += f"\\N{{\\fs{px(text.credit_size)}}} \\N{{{_inline(text.color)}}}Piano: {escape(title.pianist)}"
    events.append(
        _event(title.start, title.end, "Title", f"{{\\fad(400,600)}}{words}",
               px(96), px(96), round(video.height * 0.24))
    )

    credit = overlay.credit
    if credit:
        alignment = 9 if credit.side == "right" else 7
        events.append(
            _event(credit.start, credit.end, "Credit",
                   f"{{\\an{alignment}\\fad(600,0)}}{escape(credit.text)}",
                   px(CARD_MARGIN), px(CARD_MARGIN), px(CREDIT_TOP))
        )

    fade = round(FADE * 1000)
    padding = px(CARD_PADDING)
    for item in overlay.cards:
        body = (
            f"{{\\fad({fade},{fade})}}{escape(item.es)}"
            f"\\N{{\\fs{px(card.en_size * 0.6)}}} "
            f"\\N{{\\fs{px(card.en_size)}{_inline(text.accent)}}}{escape(item.en)}"
        )
        events.append(
            _event(item.start, item.end, "Card", body,
                   item.x + padding, video.width - item.x - item.width + padding, item.y + padding)
        )

    return "\n".join(
        [
            "[Script Info]",
            "ScriptType: v4.00+",
            f"PlayResX: {video.width}",
            f"PlayResY: {video.height}",
            "WrapStyle: 0",
            "ScaledBorderAndShadow: yes",
            "",
            "[V4+ Styles]",
            _FORMAT,
            *styles,
            "",
            "[Events]",
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
            *events,
            "",
        ]
    )


def write_ass(overlay: Overlay, video: VideoFormat, style: Style, path: Path) -> None:
    path.write_text(build_ass(overlay, video, style.text, style.card), encoding="utf-8")
