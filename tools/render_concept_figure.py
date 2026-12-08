#!/usr/bin/env python3
"""Render the concept figure and its Mermaid source from one node table.

The concept figure is this repository's front door: it is the first thing a
reader sees and the first thing a reviewer checks.  It therefore has to show
exactly the pipeline its own caption describes, and it has to be regenerable
from committed code, so that a picture cannot survive a change of plan.

The renderer is deterministic by construction: the layout is a fixed table of
boxes and connectors, the output is plain text, and no timestamp, digest or
random value is written into the artefact.  Two runs therefore produce
byte-identical files, which is what makes the check mode meaningful.

Usage:
    python tools/render_concept_figure.py           # write the artefacts
    python tools/render_concept_figure.py --check   # verify, do not write
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Dict, List, NamedTuple, Sequence, Tuple
from xml.etree import ElementTree

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIGURE_PATH = os.path.join(REPO_ROOT, "docs", "figures", "01-concept-schematic.svg")
NOTE_PATH = os.path.join(REPO_ROOT, "docs", "figures", "concept_figure.md")
INTRO_PATH = os.path.join(REPO_ROOT, "docs", "INTRODUCTION.md")
EXTENDED_INTRO_PATH = os.path.join(REPO_ROOT, "docs", "EXTENDED_INTRODUCTION.md")

#: Newline character, spelled out so that this file carries no escape.
NL = chr(10)

#: Double quote character, spelled out so that this file carries no escape.
DQ = chr(34)

#: Fence that opens and closes a Mermaid block.
FENCE = chr(96) * 3

#: Markers delimiting the generated Mermaid block inside the figure note.
BEGIN_MARKER = "<!-- BEGIN GENERATED MERMAID -->"
END_MARKER = "<!-- END GENERATED MERMAID -->"

#: Canvas of the rendered figure, in user units.
CANVAS_WIDTH = 1660
CANVAS_HEIGHT = 560

#: Geometry of one box in the figure.
TITLE_SIZE = 15
TEXT_SIZE = 13
LINE_HEIGHT = 20
PADDING = 14

#: The layout of the concept figure.  This table is the single source of
#: truth: the SVG and the Mermaid source are both generated from it, so the
#: picture and its editable source cannot drift apart.
#:
#: Each entry is (key, title, lines, x, width).  The vertical position is
#: computed so that every column is centred on the canvas.
LAYOUT = (
    ("A", "snRNA-seq atlas",
     ("~1.2M nuclei, genome-wide", "defines disease cell states",
      "DAM microglia, DAA astrocytes,", "vulnerable neurons"), 40, 260),
    ("B1", "cell2location", (), 340, 190),
    ("B2", "Tangram", (), 340, 190),
    ("B3", "scVI/scANVI", (), 340, 190),
    ("C", "Benchmark",
     ("on held-out matched cells:", "mask, re-map, score accuracy"), 570, 250),
    ("D", "Winner", ("per-cell state labels", "+ uncertainty"), 860, 210),
    ("E", "MERFISH coordinates",
     ("states at (x, y)", "compared to companion niche maps"), 1110, 270),
    ("F", "State layer", ("consumed by later work",), 1420, 200),
)

#: The connectors of the concept figure, in drawing order.  The third element
#: marks a connector that is drawn dashed.
EDGES = (
    ("A", "B1", False),
    ("A", "B2", False),
    ("A", "B3", False),
    ("B1", "C", False),
    ("B2", "C", False),
    ("B3", "C", False),
    ("C", "D", False),
    ("D", "E", False),
    ("E", "F", True),
)

#: The pipeline stages the caption names.  Every token of every stage has to
#: appear in the caption, in the alternative text of the figure and in the
#: rendered figure, so that the three copies of the description cannot drift.
REQUIRED_STAGES = (
    ("the snRNA-seq states", ("snRNA-seq", "disease cell states", "DAM microglia",
                              "DAA astrocytes", "vulnerable neurons")),
    ("the three candidate methods", ("cell2location", "Tangram", "scVI/scANVI")),
    ("the held-out benchmark", ("held-out", "matched cells")),
    ("the winner and its uncertainty", ("winner", "uncertainty")),
    ("the MERFISH coordinates", ("MERFISH", "coordinates")),
    ("the companion niche maps", ("companion niche maps",)),
)


class Box(NamedTuple):
    """A labelled rectangle of the concept figure.

    Attributes:
        title: Bold first line of the box.
        lines: Further lines of the box, in order.
        x: Left edge of the box, in user units.
        y: Top edge of the box, in user units.
        width: Width of the box, in user units.
        height: Height of the box, in user units.
    """

    title: str
    lines: Tuple[str, ...]
    x: int
    y: int
    width: int
    height: int

    @property
    def text(self) -> str:
        """Return every string the box displays, joined by newlines."""
        return NL.join((self.title,) + self.lines)

    @property
    def right(self) -> int:
        """Return the x coordinate of the right edge of the box."""
        return self.x + self.width

    @property
    def middle_y(self) -> int:
        """Return the y coordinate of the vertical centre of the box."""
        return self.y + self.height // 2

def _boxes() -> Dict[str, Box]:
    """Return the fixed layout of the concept figure.

    Returns:
        Mapping from box key to :class:`Box`.
    """
    heights = {key: 2 * PADDING + (len(lines) + 1) * LINE_HEIGHT
               for key, _, lines, _, _ in LAYOUT}
    boxes: Dict[str, Box] = {}
    for key, title, lines, x, width in LAYOUT:
        height = heights[key]
        boxes[key] = Box(title=title, lines=tuple(lines), x=x,
                         y=(CANVAS_HEIGHT - height) // 2, width=width, height=height)
    # The three method boxes are stacked as a group and centred together.
    gap = 24
    stacked = ("B1", "B2", "B3")
    total = sum(heights[key] for key in stacked) + gap * (len(stacked) - 1)
    top = (CANVAS_HEIGHT - total) // 2
    for offset, key in enumerate(stacked):
        box = boxes[key]
        boxes[key] = box._replace(y=top + offset * (box.height + gap))
    return boxes


def _escape(text: str) -> str:
    """Return text escaped for use in XML character data."""
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _render_svg(boxes: Dict[str, Box], caption: str) -> str:
    """Render the concept figure as an SVG document.

    Args:
        boxes: Layout of the figure, keyed by box identifier.
        caption: Caption of the figure, used as its accessible description.

    Returns:
        The SVG document as text, ending with a newline.
    """
    out: List[str] = []
    out.append('<?xml version="1.0" encoding="UTF-8"?>')
    out.append(
        '<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        'viewBox="0 0 {w} {h}" role="img" aria-label="{aria}">'.format(
            w=CANVAS_WIDTH, h=CANVAS_HEIGHT, aria=_escape(caption)))
    out.append("  <title>Concept figure: mapping snRNA-seq disease states onto "
               "MERFISH space</title>")
    out.append("  <desc>{}</desc>".format(_escape(caption)))
    out.append('  <rect x="0" y="0" width="{w}" height="{h}" fill="#ffffff"/>'.format(
        w=CANVAS_WIDTH, h=CANVAS_HEIGHT))
    out.append('  <g fill="none" stroke="#4a5568" stroke-width="1.6">')
    for source, target, dashed in EDGES:
        start = boxes[source]
        end = boxes[target]
        x1, y1 = start.right, start.middle_y
        x2, y2 = end.x, end.middle_y
        dash = ' stroke-dasharray="7 5"' if dashed else ""
        out.append('    <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"{dash}/>'.format(
            x1=x1, y1=y1, x2=x2 - 9, y2=y2, dash=dash))
        out.append('    <polygon points="{x},{y} {a},{b} {c},{d}" fill="#4a5568" '
                   'stroke="none"/>'.format(x=x2, y=y2, a=x2 - 11, b=y2 - 6,
                                           c=x2 - 11, d=y2 + 6))
    out.append("  </g>")
    out.append('  <g stroke="#2d3748" stroke-width="1.6" fill="#f7fafc">')
    for key in sorted(boxes):
        box = boxes[key]
        out.append('    <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" ry="8"/>'.format(
            x=box.x, y=box.y, w=box.width, h=box.height))
    out.append("  </g>")
    out.append('  <g fill="#1a202c" font-family="Helvetica, Arial, sans-serif">')
    for key in sorted(boxes):
        box = boxes[key]
        first = box.y + PADDING + LINE_HEIGHT
        out.append('    <text x="{x}" y="{y}" font-size="{s}" font-weight="bold" '
                   'text-anchor="middle">{text}</text>'.format(
                       x=box.x + box.width // 2, y=first, s=TITLE_SIZE,
                       text=_escape(box.title)))
        for offset, line in enumerate(box.lines, start=1):
            out.append('    <text x="{x}" y="{y}" font-size="{s}" text-anchor="middle">'
                       '{text}</text>'.format(x=box.x + box.width // 2,
                                              y=first + offset * LINE_HEIGHT,
                                              s=TEXT_SIZE, text=_escape(line)))
    out.append("  </g>")
    out.append("</svg>")
    return NL.join(out) + NL


def _render_mermaid(boxes: Dict[str, Box]) -> str:
    """Render the Mermaid source of the concept figure.

    Args:
        boxes: Layout of the figure, keyed by box identifier.

    Returns:
        The Mermaid block as text, including its fence.
    """
    labels = {}
    for key, box in boxes.items():
        labels[key] = "<br/>".join((box.title,) + box.lines).replace('"', "'")
    lines = [FENCE + "mermaid", "flowchart LR"]
    drawn = set()
    for source, target, dashed in EDGES:
        arrow = "-.->" if dashed else "-->"
        if (source, target) in drawn:
            lines.append("    {s} {a} {t}".format(s=source, a=arrow, t=labels[target]))
        else:
            lines.append("    {s} {a} {t}".format(s=source, a=arrow,
                                                 t=chr(34) + labels[target] + chr(34)))
            drawn.add((source, target))
    lines.append(FENCE)
    return NL.join(lines) + NL


def _read(path: str) -> str:
    """Return the contents of a file."""
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def _caption_of(note_text: str) -> str:
    """Return the caption held by the figure note.

    Args:
        note_text: Contents of the figure note.

    Returns:
        The caption text.

    Raises:
        ValueError: If the note carries no caption.
    """
    for line in note_text.splitlines():
        if line.startswith("**Caption:**"):
            return line[len("**Caption:**"):].strip()
    raise ValueError("{} carries no caption line".format(NOTE_PATH))


def _alt_text_of(markdown_text: str) -> str:
    """Return the alternative text of the concept figure in a document.

    Args:
        markdown_text: Contents of the document.

    Returns:
        The alternative text.

    Raises:
        ValueError: If the document has no alternative text for the figure.
    """
    for line in markdown_text.splitlines():
        if "![" in line and "01-concept-schematic" in line:
            start = line.index("![") + 2
            end = line.index("]", start)
            return line[start:end]
    raise ValueError("no alternative text found for the concept figure")


def _mermaid_block(note_text: str) -> str:
    """Return the generated Mermaid block held by the figure note.

    Args:
        note_text: Contents of the figure note.

    Returns:
        The Mermaid block, including its fence.

    Raises:
        ValueError: If the note carries no generated Mermaid block.
    """
    begin = note_text.find(BEGIN_MARKER)
    end = note_text.find(END_MARKER)
    if begin < 0 or end < 0 or end < begin:
        raise ValueError("{} carries no generated Mermaid block".format(NOTE_PATH))
    return note_text[note_text.find(NL, begin) + 1:end].strip() + NL


def _replace_mermaid_block(note_text: str, block: str) -> str:
    """Return the figure note with its generated Mermaid block replaced.

    Args:
        note_text: Contents of the figure note.
        block: The Mermaid block to install.

    Returns:
        The updated note.
    """
    begin = note_text.find(BEGIN_MARKER)
    end = note_text.find(END_MARKER)
    if begin < 0 or end < 0 or end < begin:
        raise ValueError("{} carries no generated Mermaid block".format(NOTE_PATH))
    head = note_text[: note_text.find(NL, begin) + 1]
    tail = note_text[end:]
    return head + block + NL + tail


def _check_stages(caption: str, alt_texts: Sequence[str], figure_text: str) -> List[str]:
    """Return the stages that one of the three descriptions does not name.

    Args:
        caption: Caption of the figure.
        alt_texts: Alternative text of the figure, one per document that
            displays it.
        figure_text: Every string the rendered figure displays.

    Returns:
        A message per stage that is missing somewhere; empty when every stage
        is named everywhere.
    """
    problems: List[str] = []
    for stage, tokens in REQUIRED_STAGES:
        for token in tokens:
            if token.lower() not in caption.lower():
                problems.append("the caption does not name {} ({})".format(stage, token))
            if token.lower() not in figure_text.lower():
                problems.append("the figure does not show {} ({})".format(stage, token))
            for alt_text in alt_texts:
                if token.lower() not in alt_text.lower():
                    problems.append("the alternative text does not name {} ({})".format(
                        stage, token))
    return problems


def _run(check_only: bool) -> int:
    """Render the concept figure, or check the committed artefacts.

    Args:
        check_only: Whether to report differences instead of writing files.

    Returns:
        The process exit code, zero when every check passes.
    """
    notes: List[str] = []
    note_text = _read(NOTE_PATH)
    caption = _caption_of(note_text)
    boxes = _boxes()
    svg = _render_svg(boxes, caption)
    mermaid = _render_mermaid(boxes)

    # A byte comparison alone would not notice a figure that no viewer can
    # open, so the rendered document is parsed as XML as well.
    try:
        ElementTree.fromstring(svg)
    except ElementTree.ParseError as exc:
        notes.append("the rendered figure is not well-formed XML: {}".format(exc))

    if check_only:
        tracked = _read(FIGURE_PATH) if os.path.exists(FIGURE_PATH) else ""
        if tracked != svg:
            notes.append("{} does not match a fresh rendering".format(
                os.path.relpath(FIGURE_PATH, REPO_ROOT)))
        try:
            if _mermaid_block(note_text) != mermaid:
                notes.append("the Mermaid block of {} does not match a fresh rendering".format(
                    os.path.relpath(NOTE_PATH, REPO_ROOT)))
        except ValueError as exc:
            notes.append(str(exc))
    else:
        with open(FIGURE_PATH, "w", encoding="utf-8") as handle:
            handle.write(svg)
        with open(NOTE_PATH, "w", encoding="utf-8") as handle:
            handle.write(_replace_mermaid_block(note_text, mermaid))

    figure_text = NL.join(box.text for box in boxes.values())
    alt_texts = [_alt_text_of(_read(path)) for path in (INTRO_PATH, EXTENDED_INTRO_PATH)]
    notes.extend(_check_stages(caption, alt_texts, figure_text))

    for note in notes:
        print("FAIL: {}".format(note))
    if notes:
        return 1
    print("PASS: the concept figure matches its caption and a fresh rendering")
    return 0


def main(argv: Sequence[str]) -> int:
    """Render or verify the concept figure.

    Args:
        argv: Command line arguments.

    Returns:
        The process exit code.
    """
    parser = argparse.ArgumentParser(description="Render the concept figure.")
    parser.add_argument("--check", action="store_true",
                        help="verify the committed artefacts instead of writing them")
    args = parser.parse_args(argv)
    return _run(bool(args.check))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

