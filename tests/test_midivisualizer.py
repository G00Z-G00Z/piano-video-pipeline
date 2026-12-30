from piano_video.adapters.midivisualizer import build_config


def lines(visualizer=None, **kwargs):
    options = {"preroll": 4.5, "background": "background.png", "left": "#00ff00", "right": "#ff0000"}
    options.update(kwargs)
    return build_config(visualizer=visualizer or {}, **options).splitlines()


def values(config):
    return dict(line.split(" ", 1) for line in config[1:])


def test_the_first_line_is_the_version_or_every_key_is_ignored():
    assert lines()[0] == "7 3"


def test_hands_are_colored_by_channel_set():
    config = values(lines())
    assert config["sets-mode"] == "0" and config["colors-per-set"] == "1"
    assert config["color-major"] == "1 0 0"  # set 0 has no suffix: right hand
    assert config["color-major-1"] == "0 1 0"
    assert config["preroll"] == "4.5"
    assert config["bg-img-path"] == "background.png" and config["show-bg-img"] == "1"


def test_user_options_pass_through_and_override_derived_colors():
    config = values(lines({"show-particles": False, "particles-count": 7, "color-major": [0.1, 0.2, 0.3],
                           "quality": "LOW", "min-key": 36}))
    assert config["show-particles"] == "0"
    assert config["particles-count"] == "7"
    assert config["color-major"] == "0.1 0.2 0.3"
    assert config["quality"] == "LOW" and config["min-key"] == "36"


def test_tiny_numbers_are_not_written_in_scientific_notation():
    assert values(lines({"bg-img-scroll-x": 0.00001}))["bg-img-scroll-x"] == "0.00001"
