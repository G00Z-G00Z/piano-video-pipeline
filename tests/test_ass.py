from piano_video.adapters.ass import ass_color, ass_time, build_ass, build_cover_ass, escape
from piano_video.domain.overlay import CardBox, Credit, Overlay, TitleCard
from piano_video.domain.settings import CardStyle, TextStyle, VideoFormat
from piano_video.domain.thumbnail import Cover


def document(**changes):
    values = {
        "title": TitleCard(0, 3.5, "Arabesque", "Burgmüller", "Ana"),
        "credit": Credit(3.5, 60.0, "right", "Piano: Ana"),
        "cards": (CardBox(6.5, 12.25, 32, 460, 183, 700, "Hola {mundo}", "Hi"),),
    }
    values.update(changes)
    return build_ass(Overlay(**values), VideoFormat(1920, 1080, 60), TextStyle(), CardStyle())


def test_times_are_h_mm_ss_cc():
    assert ass_time(0) == "0:00:00.00"
    assert ass_time(3725.456) == "1:02:05.46"
    assert ass_time(59.999) == "0:01:00.00"


def test_colors_are_alpha_blue_green_red():
    assert ass_color("#112233") == "&H00332211"
    assert ass_color("#112233", opacity=0.0) == "&HFF332211"


def test_user_text_cannot_inject_override_tags_or_events():
    text = escape("a{\\an1}b\\Nc\nDialogue: x")
    assert "\n" not in text
    assert "\\{" in text and "\\}" in text
    assert "\\an1" not in text and "\\N" not in text


def test_events_cover_title_credit_and_cards():
    events = [line for line in document().splitlines() if line.startswith("Dialogue:")]
    assert len(events) == 3
    assert "Arabesque" in events[0] and "Piano: Ana" in events[0]
    card = events[2]
    assert card.startswith("Dialogue: 0,0:00:06.50,0:00:12.25,Card,,50,1446,201,,")
    assert "\\fad(600,600)" in card
    assert card.index("Hola \\{mundo\\}") < card.index("Hi")  # Spanish above English


def test_the_card_has_a_translucent_box_and_wraps():
    text = document()
    assert "WrapStyle: 0" in text and "PlayResY: 1080" in text
    style = next(line for line in text.splitlines() if line.startswith("Style: Card,")).split(",")
    assert style[15] == "4"  # one box behind the whole event
    assert style[6].startswith("&H") and style[6] != "&H00000000"


def test_no_credit_no_event():
    assert "Credit,," not in document(credit=None)


def test_the_cover_escapes_text_and_skips_an_empty_pianist():
    cover = Cover("A {b}", "C", "", 150, 67, 48, 288)
    text = build_cover_ass(cover, TextStyle())
    assert "PlayResX: 1280" in text and "PlayResY: 720" in text
    assert "A \\{b\\}" in text and "Piano:" not in text
    assert "Piano: Ana" in build_cover_ass(Cover("A", "C", "Ana", 150, 67, 48, 288), TextStyle())
