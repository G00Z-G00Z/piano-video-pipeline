"""Engrave the score with Verovio and draw the playback position on it."""

import bisect
import io
import re
from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np

NOTE_COLOR = "#d0213f"
MEASURE_FILL = "#fff1b8"
SVG_NS = "{http://www.w3.org/2000/svg}"


def add_note_ids(xml: str) -> str:
    """Give every <note> a unique id so partitura and Verovio share them."""
    counter = iter(range(1, 1_000_000))
    return re.sub(r"<note(?=[\s>/])(?![^>]*\sid=)", lambda _: f'<note id="n{next(counter)}"', xml)


def _written(element_id: str) -> str:
    """Verovio marks repeated passes as '<id>-rend2'; map them to the written id."""
    return re.sub(r"-rend\d+$", "", element_id)


class ActiveNotes:
    """Which score notes sound, and which measure is current, at a score position.

    Built from Verovio's timemap (repeats already expanded), positions in quarters.
    """

    def __init__(self, timemap: Iterable[dict]):
        self.positions: list[float] = []
        self.states: list[frozenset[str]] = []
        self.measures: list[str | None] = []
        sounding: set[str] = set()
        measure = None
        for entry in sorted(timemap, key=lambda e: e["qstamp"]):
            sounding -= {_written(i) for i in entry.get("off", ())}
            sounding |= {_written(i) for i in entry.get("on", ())}
            if "measureOn" in entry:
                measure = _written(entry["measureOn"])
            self.positions.append(float(entry["qstamp"]))
            self.states.append(frozenset(sounding))
            self.measures.append(measure)

    def _index(self, position: float) -> int:
        return bisect.bisect_right(self.positions, position + 1e-6) - 1

    def at(self, position: float, hold_last: bool = False) -> frozenset[str]:
        """Notes sounding at a position; with hold_last, the final chord stays lit
        past the last timemap entry (mid-piece rests still show nothing)."""
        index = self._index(position)
        if index < 0:
            return frozenset()
        if hold_last and index == len(self.states) - 1:
            while index > 0 and not self.states[index]:
                index -= 1
        return self.states[index]

    def measure_at(self, position: float) -> str | None:
        index = self._index(position)
        return self.measures[index] if index >= 0 else None


@dataclass(frozen=True)
class ScoreState:
    page: int
    measure: str | None
    notes: frozenset[str]


class ScoreEngraver:
    """Verovio pages sized to fit the video frame below the header."""

    def __init__(self, xml: str, width: int, height: int, scale: int = 80):
        import verovio

        self.width, self.height = width, height
        self.toolkit = verovio.toolkit()
        self.toolkit.setOptions(
            {
                "pageWidth": round(width * 100 / scale),
                "pageHeight": round(height * 100 / scale),
                "pageMarginLeft": 120,
                "pageMarginRight": 120,
                "pageMarginTop": 80,
                "pageMarginBottom": 40,
                "scale": scale,
                "header": "none",
                "footer": "none",
                "breaks": "auto",
                "justifyVertically": True,
                "spacingSystem": 14,
                "svgViewBox": True,
            }
        )
        if not self.toolkit.loadData(xml):
            raise ValueError("Verovio no pudo leer la partitura")
        self.timemap = self.toolkit.renderToTimemap({"includeMeasures": True})
        self.pages = [
            _strip(self.toolkit.renderToSVG(n)) for n in range(1, self.toolkit.getPageCount() + 1)
        ]
        self.page_of: dict[str, int] = {}
        for number, svg in enumerate(self.pages):
            for element_id in re.findall(r'<g id="([^"]+)" class="(?:measure|note)', svg):
                self.page_of[element_id] = number
        if not self.page_of:
            raise RuntimeError("no se encontraron compases ni notas en el SVG de Verovio")

    def state(self, measure: str | None, notes: frozenset[str]) -> ScoreState:
        page = self.page_of.get(measure, 0) if measure else 0
        visible = frozenset(n for n in notes if self.page_of.get(n) == page)
        return ScoreState(page, measure, visible)

    def svg(self, state: ScoreState) -> bytes:
        from lxml import etree

        root = etree.fromstring(self.pages[state.page].encode())
        for element in root.iter(f"{SVG_NS}g"):
            element_id = element.get("id")
            if element_id in state.notes:
                _paint(element)
                parent = element.getparent()
                if parent is not None and "chord" in (parent.get("class") or ""):
                    _paint(parent)
            elif element_id == state.measure:
                box = _staff_box(element)
                if box:
                    x0, y0, x1, y1 = box
                    rect = etree.Element(
                        f"{SVG_NS}rect",
                        x=str(x0), y=str(y0 - 250), width=str(x1 - x0), height=str(y1 - y0 + 500),
                        rx="120", style=f"fill:{MEASURE_FILL};stroke:none",
                    )
                    element.insert(0, rect)
        return etree.tostring(root)

    def image(self, state: ScoreState) -> np.ndarray:
        import cairosvg
        from PIL import Image

        png = cairosvg.svg2png(
            bytestring=self.svg(state),
            output_width=self.width,
            output_height=self.height,
            background_color="white",
        )
        return np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))


def _paint(element) -> None:
    element.set("color", NOTE_COLOR)
    element.set("style", f"fill:{NOTE_COLOR};stroke:{NOTE_COLOR};color:{NOTE_COLOR}")


def _strip(svg: str) -> str:
    """Drop the tempo mark (its note glyph does not render) and the part label."""
    from lxml import etree

    root = etree.fromstring(svg.encode())
    for element in list(root.iter(f"{SVG_NS}g")):
        classes = (element.get("class") or "").split()
        if "tempo" in classes or "label" in classes or "labelAbbr" in classes:
            element.getparent().remove(element)
    return etree.tostring(root).decode()


def _staff_box(measure) -> tuple[float, float, float, float] | None:
    """Bounding box of the staff lines of a measure, in SVG units."""
    xs, ys = [], []
    for path in measure.iter(f"{SVG_NS}path"):
        parent = path.getparent()
        if parent is None or parent.get("class") != "staff":
            continue
        numbers = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", path.get("d", ""))]
        if len(numbers) == 4:
            xs += numbers[0::2]
            ys += numbers[1::2]
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)
