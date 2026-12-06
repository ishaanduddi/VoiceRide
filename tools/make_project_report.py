"""Build the VoiceRiders project report in the course's project-report format.

Structure follows 22AIE401_ProjectReport_Sample.pdf (cover, certificate,
declaration, acknowledgement, abstract, lists, eight chapters, references,
appendices A-E). That sample was written for a Reinforcement Learning course;
the RL-specific sections are mapped to their NLP equivalents (MDP formulation ->
NLP pipeline formulation, reward curves -> classifier/WER results) while keeping
the same chapter and section numbering.

Inputs:
  docs/report/assets/*            figures + experiments.json  (tools/report_experiments.py)
  docs/manual/assets/*            app screenshots + workflow diagram
  ml/metrics/*.json               committed metrics of the shipped model

Outputs:
  docs/report/VoiceRiders-Project-Report.docx
  docs/report/VoiceRiders-Project-Report.pdf   (via Word COM: TOC, lists, page numbers)

Usage:
  python tools/report_experiments.py
  python tools/make_project_report.py
"""

from __future__ import annotations

import json
import os
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402
from docx import Document  # noqa: E402
from docx.enum.section import WD_SECTION  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt, RGBColor  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
ASSETS = os.path.join(ROOT, "docs", "report", "assets")
MANUAL_ASSETS = os.path.join(ROOT, "docs", "manual", "assets")
OUT_DIR = os.path.join(ROOT, "docs", "report")
DOCX = os.path.join(OUT_DIR, "VoiceRiders-Project-Report.docx")
PDF = os.path.join(OUT_DIR, "VoiceRiders-Project-Report.pdf")

FONT = "Times New Roman"
MONO = "Consolas"
BLACK = RGBColor(0, 0, 0)
GREY = RGBColor(0x55, 0x55, 0x55)

TITLE = "VoiceRiders: Noise-Robust, Hands-Free Voice Control of Music Playback for Motorcycle Riders"
SHORT_TITLE = "VoiceRiders"
TEAM_NAME = "Neural Nomads"
TEAM_NUMBER = "Team 2"
MEMBERS = [("BL.SC.U4CSE24015", "Ishaan Balakrishna Duddi"), ("BL.SC.U4CSE24028", "MD Thejas"),
           ("BL.SC.U4CSE24033", "Padmanabhuni Jai Abhinav"), ("BL.SC.U4CSE24040", "Praveen Raj S")]
COURSE_CODE = "23CSE471"
COURSE_TITLE = "Natural Language Processing"
SECTION = "CSE-A"
FACULTY = ("Nandu C Nair", "Aniket")
FACULTY_TEXT = " and ".join(FACULTY)
SCHOOL = "Amrita School of Computing, Bengaluru"
DEGREE = "Computer Science and Engineering"

SCREENSHOTS_DIR = os.path.join(ROOT, "docs", "screenshots")
SCREENSHOTS = [
    ("onboarding_setup.jpg", "First-run setup: Spotify connected, speech model downloaded"),
    ("home.jpg", "Home: Spotify Premium connected, playlist selected, Adaptive Audio, Start Ride Mode"),
    ("ride_listening.jpg", "Ride Mode listening, before a command"),
    ("ride_microphone.jpg", "Ride Mode microphone diagnostics: level, adaptive noise floor, VAD state"),
    ("ride_success_card.jpg", "Executed command: “play one name” → PLAY_SONG, confidence 0.60, execute"),
    ("ride_playing.jpg", "Result: One Name (From “Jailer 2”) playing on the phone"),
    ("ride_rejected_noise.jpg", "Rejected input: music/noise only → UNKNOWN, confidence 0.19, reject"),
    ("settings_recognition.jpg", "Settings: spoken feedback, confidence threshold, microphone choice"),
    ("settings_speech_updates.jpg", "Settings: on-device Whisper model, app updates, configuration"),
]
EXP = json.load(open(os.path.join(ASSETS, "experiments.json"), encoding="utf-8"))
COMMITTED = json.load(open(os.path.join(ROOT, "ml", "metrics", "intent_metrics.json"), encoding="utf-8"))
WER = json.load(open(os.path.join(ROOT, "ml", "metrics", "asr_wer.json"), encoding="utf-8"))


def f3(x: float) -> str:
    return f"{x:.3f}"


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


A = EXP["approaches"]
N_RUNS = EXP["runs"]
N_UTT = EXP["dataset"]["utterances"]
N_TEST = COMMITTED["heldOutSize"]


# =========================================================================== #
# diagrams
# =========================================================================== #
def _box(ax, x, y, w, h, text, fc, fs=9, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fc, ec="#333333", lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", wrap=True)


def _arrow(ax, x1, y1, x2, y2, text=None, both=False):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="<->" if both else "->", lw=1.2, color="#333333"))
    if text:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, text, ha="center", fontsize=8, color="#333333")


def make_diagrams() -> None:
    # Environment interaction diagram
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.2)
    ax.axis("off")
    _box(ax, 0.2, 2.0, 1.8, 1.1, "Rider\n(speaks command)", "#fde2c8", bold=True)
    _box(ax, 0.2, 4.0, 1.8, 0.9, "Noise sources\nwind · engine · traffic", "#f6d0d0", fs=8)
    _box(ax, 2.8, 0.4, 4.4, 4.5, "", "#eef3fb")
    ax.text(5.0, 4.6, "VoiceRiders NLP engine (on the phone)", ha="center", fontsize=9, fontweight="bold")
    _box(ax, 3.1, 3.5, 1.8, 0.8, "Microphone\n+ energy VAD", "#dbe8f8", fs=8)
    _box(ax, 5.1, 3.5, 1.8, 0.8, "Whisper ASR\n(whisper.cpp)", "#dbe8f8", fs=8)
    _box(ax, 5.1, 2.2, 1.8, 0.9, "Normalise → intent\n→ entities → fuzzy", "#d9f0e0", fs=8)
    _box(ax, 3.1, 2.2, 1.8, 0.9, "Context manager\n(playback state)", "#d9f0e0", fs=8)
    _box(ax, 3.1, 0.8, 3.8, 0.9, "Confidence engine → execute / stay silent\n→ command dispatcher",
         "#fbeccc", fs=8)
    _box(ax, 8.0, 2.4, 1.8, 1.1, "Spotify Web API\n(playback)", "#e2dcf5", bold=True, fs=8)
    _box(ax, 8.0, 0.6, 1.8, 1.1, "TTS reply +\nUI card", "#e2dcf5", fs=8)
    _arrow(ax, 2.0, 2.6, 3.1, 3.8, "speech")
    _arrow(ax, 2.0, 4.4, 3.1, 4.1)
    _arrow(ax, 4.9, 3.9, 5.1, 3.9)
    _arrow(ax, 6.0, 3.5, 6.0, 3.1)
    _arrow(ax, 4.9, 2.65, 5.1, 2.65, both=True)
    _arrow(ax, 6.0, 2.2, 6.0, 1.7)
    _arrow(ax, 6.9, 1.4, 8.0, 2.8, "action")
    _arrow(ax, 6.9, 1.1, 8.0, 1.1)
    _arrow(ax, 8.9, 2.4, 8.9, 1.7)
    _arrow(ax, 8.0, 3.3, 4.9, 2.9)
    ax.text(6.6, 3.25, "state (playing, volume, track)", fontsize=7, color="#333333", rotation=-8)
    _arrow(ax, 8.0, 0.9, 2.0, 2.1)
    ax.text(4.1, 0.15, "audio feedback: music / spoken confirmation", fontsize=7, color="#333333")
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, "fig_interaction.png"), dpi=220)
    plt.close(fig)

    # Layered system architecture
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.2)
    ax.axis("off")
    layers = [
        ("Presentation (Expo Router screens: Home, Ride Mode, Settings, Onboarding)", "#e2dcf5"),
        ("Ride Mode orchestration (useRideMode) · composition root (appServices)", "#fbeccc"),
        ("Voice front-end: microphone stream · energy VAD · pre-roll · ASR providers (Whisper / cloud / mock)",
         "#dbe8f8"),
        ("NLP engine: normalisation · hybrid intent classifier · entity extraction · fuzzy matcher · "
         "context · confidence · dispatcher", "#d9f0e0"),
        ("Adaptive Audio (noise zones, hysteresis, cooldown)  |  Spotify layer (PKCE auth, Web API, track selection)",
         "#f6d0d0"),
        ("Platform: React Native 0.86 / Expo SDK 57 · whisper.rn · expo-audio · secure storage · OAuth relay",
         "#eeeeee"),
    ]
    for i, (text, colour) in enumerate(layers):
        y = 5.2 - i * 0.98
        _box(ax, 0.2, y, 9.6, 0.78, text, colour, fs=8.3)
        if i < len(layers) - 1:
            _arrow(ax, 5.0, y, 5.0, y - 0.2, both=True)
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, "fig_architecture.png"), dpi=220)
    plt.close(fig)

    # Training / export workflow
    fig, ax = plt.subplots(figsize=(8, 2.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 2.2)
    ax.axis("off")
    steps = [("commands.jsonl\n(labelled utterances)", "#fbeccc"), ("Stratified split\n70 / 30", "#eeeeee"),
             ("TF-IDF (1-2 gram)\n+ Logistic Regression", "#d9f0e0"), ("Export model.json\n(vocab, IDF, W, b)",
                                                                       "#dbe8f8"),
             ("TypeScript inference\non the phone", "#e2dcf5")]
    for i, (text, colour) in enumerate(steps):
        x = 0.1 + i * 2.0
        _box(ax, x, 0.6, 1.75, 1.0, text, colour, fs=7.8)
        if i < len(steps) - 1:
            _arrow(ax, x + 1.75, 1.1, x + 2.0, 1.1)
    ax.text(5.0, 0.15, "evaluate_intent_classifier.py re-runs the exported weights in Python to verify parity",
            ha="center", fontsize=7.5, color="#333333")
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, "fig_training_pipeline.png"), dpi=220)
    plt.close(fig)


# =========================================================================== #
# low-level docx helpers
# =========================================================================== #
def set_font(run, name=FONT, size=None, bold=None, italic=None, color=None):
    run.font.name = name
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), name)


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def table_borders(table, color="000000", size=4):
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(size))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    table._tbl.tblPr.append(borders)


def no_borders(table):
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        borders.append(el)
    table._tbl.tblPr.append(borders)


def field_run(paragraph, instr, placeholder="1", size=None, bold=None):
    run = paragraph.add_run()
    for kind, payload in (("begin", None), ("instr", instr), ("separate", None), ("text", placeholder),
                          ("end", None)):
        if kind == "instr":
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = payload
        elif kind == "text":
            el = OxmlElement("w:t")
            el.text = payload
        else:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        run._r.append(el)
    set_font(run, size=size, bold=bold)
    return run


class Report:
    def __init__(self):
        self.doc = Document()
        self._fresh = False
        self._setup()

    # ------------------------------------------------------------------ setup
    def _setup(self):
        doc = self.doc
        sec = doc.sections[0]
        sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
        sec.top_margin, sec.bottom_margin = Cm(2.5), Cm(2.5)
        sec.left_margin, sec.right_margin = Cm(3.0), Cm(2.0)
        sec.header_distance, sec.footer_distance = Cm(1.2), Cm(1.2)

        normal = doc.styles["Normal"]
        normal.font.name = FONT
        normal.font.size = Pt(12)
        normal.paragraph_format.space_after = Pt(6)
        normal.paragraph_format.line_spacing = 1.5
        rpr = normal.element.get_or_add_rPr()
        rf = OxmlElement("w:rFonts")
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rf.set(qn(attr), FONT)
        rpr.append(rf)

        for name, size, before, after in (("Heading 1", 16, 0, 18), ("Heading 2", 13, 12, 6),
                                          ("Heading 3", 12, 8, 4)):
            st = doc.styles[name]
            st.font.name = FONT
            st.font.size = Pt(size)
            st.font.bold = True
            st.font.color.rgb = BLACK
            st.font.italic = False
            st.paragraph_format.space_before = Pt(before)
            st.paragraph_format.space_after = Pt(after)
            st.paragraph_format.keep_with_next = True
            st.paragraph_format.line_spacing = 1.15
            srpr = st.element.get_or_add_rPr()
            srf = srpr.find(qn("w:rFonts"))
            if srf is None:
                srf = OxmlElement("w:rFonts")
                srpr.append(srf)
            for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                srf.set(qn(attr), FONT)
            for theme_attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
                if srf.get(qn(theme_attr)) is not None:
                    del srf.attrib[qn(theme_attr)]

        cap = doc.styles["Caption"]
        cap.font.name = FONT
        cap.font.size = Pt(10)
        cap.font.bold = True
        cap.font.italic = False
        cap.font.color.rgb = BLACK
        cap.paragraph_format.space_after = Pt(10)
        cap.paragraph_format.line_spacing = 1.0

        for name in ("TOC 1", "TOC 2", "Table of Figures"):
            try:
                st = doc.styles[name]
            except KeyError:
                st = doc.styles.add_style(name, 1)
            st.font.name = FONT
            st.font.size = Pt(11.5)
            st.paragraph_format.space_after = Pt(2)
            st.paragraph_format.line_spacing = 1.15

    def _footer_page_number(self, section, fmt, start=None):
        sect_pr = section._sectPr
        pg = sect_pr.find(qn("w:pgNumType"))
        if pg is None:
            pg = OxmlElement("w:pgNumType")
            sect_pr.append(pg)
        pg.set(qn("w:fmt"), fmt)
        if start is not None:
            pg.set(qn("w:start"), str(start))
        section.footer.is_linked_to_previous = False
        fp = section.footer.paragraphs[0]
        for r in list(fp.runs):
            r._r.getparent().remove(r._r)
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        field_run(fp, "PAGE", size=11)

    def _header(self, section, text):
        section.header.is_linked_to_previous = False
        hp = section.header.paragraphs[0]
        hp.text = ""
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r = hp.add_run(text)
        set_font(r, size=9, italic=True, color=GREY)

    def new_section(self, fmt, start=None, header=None):
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        self._fresh = True
        self._footer_page_number(sec, fmt, start)
        if header is not None:
            self._header(sec, header)
        return sec

    # --------------------------------------------------------------- blocks
    def p(self, text="", size=12, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=6,
          before=0, spacing=None, indent_first=False):
        para = self.doc.add_paragraph()
        para.alignment = align
        para.paragraph_format.space_after = Pt(after)
        para.paragraph_format.space_before = Pt(before)
        if spacing is not None:
            para.paragraph_format.line_spacing = spacing
        if indent_first:
            para.paragraph_format.first_line_indent = Cm(1.0)
        if text:
            self._rich(para, text, size, bold, italic)
        return para

    @staticmethod
    def _rich(para, text, size=12, bold=False, italic=False):
        """**bold** and *italic* inline markup."""
        for chunk in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
            if not chunk:
                continue
            if chunk.startswith("**"):
                set_font(para.add_run(chunk[2:-2]), size=size, bold=True, italic=italic)
            elif chunk.startswith("*"):
                set_font(para.add_run(chunk[1:-1]), size=size, bold=bold, italic=True)
            else:
                set_font(para.add_run(chunk), size=size, bold=bold, italic=italic)

    def body(self, *paragraphs):
        for text in paragraphs:
            self.p(text)

    def bullets(self, items, numbered=False):
        # Numbered lists are numbered by hand: Word's "List Number" style keeps
        # counting across the whole document instead of restarting per list.
        for n, item in enumerate(items, start=1):
            para = self.doc.add_paragraph(style=None if numbered else "List Bullet")
            para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            para.paragraph_format.space_after = Pt(3)
            para.paragraph_format.line_spacing = 1.3
            if numbered:
                para.paragraph_format.left_indent = Cm(0.9)
                para.paragraph_format.first_line_indent = Cm(-0.6)
                set_font(para.add_run(f"{n}. "), size=12)
            self._rich(para, item)

    def h1(self, text, page_break=True):
        h = self.doc.add_heading(level=1)
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = h.add_run(text)
        set_font(r, size=16, bold=True, color=BLACK)
        if page_break and not self._fresh:
            h.paragraph_format.page_break_before = True
        self._fresh = False
        return h

    def chapter(self, number, title):
        h = self.doc.add_heading(level=1)
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        h.paragraph_format.page_break_before = not self._fresh
        self._fresh = False
        r = h.add_run(f"CHAPTER {number}")
        set_font(r, size=14, bold=True, color=BLACK)
        r.add_break()
        r2 = h.add_run(title.upper())
        set_font(r2, size=16, bold=True, color=BLACK)

    def h2(self, text):
        h = self.doc.add_heading(level=2)
        set_font(h.add_run(text), size=13, bold=True, color=BLACK)

    def h3(self, text):
        h = self.doc.add_heading(level=3)
        set_font(h.add_run(text), size=12, bold=True, color=BLACK)

    def unnumbered_heading(self, text, toc=True):
        """Front-matter heading: centred, page break, in the TOC at level 1."""
        if toc:
            return self.h1(text)
        para = self.p(text, size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=18)
        para.paragraph_format.page_break_before = True
        return para

    def caption(self, label, text):
        para = self.doc.add_paragraph(style="Caption")
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = para.add_run(f"{label} ")
        set_font(r, size=10, bold=True)
        field_run(para, f"SEQ {label} \\* ARABIC", size=10, bold=True)
        r = para.add_run(f": {text}")
        set_font(r, size=10, bold=True)
        return para

    def figure(self, path, width_cm, text):
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.space_before = Pt(6)
        para.paragraph_format.space_after = Pt(2)
        para.paragraph_format.keep_with_next = True
        para.paragraph_format.line_spacing = 1.0
        para.add_run().add_picture(path, width=Cm(width_cm))
        self.caption("Figure", text)

    def table(self, headers, rows, widths, text=None, size=10, align_first_left=True):
        if text:
            cap = self.caption("Table", text)
            cap.paragraph_format.keep_with_next = True
            cap.paragraph_format.space_after = Pt(4)
        t = self.doc.add_table(rows=1, cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        table_borders(t)
        for i, h in enumerate(headers):
            c = t.rows[0].cells[i]
            c.width = Cm(widths[i])
            shade(c, "D9E2F3")
            c.text = ""
            para = c.paragraphs[0]
            para.paragraph_format.space_after = Pt(0)
            para.paragraph_format.line_spacing = 1.0
            set_font(para.add_run(h), size=size, bold=True)
        # repeat header row
        trpr = t.rows[0]._tr.get_or_add_trPr()
        th = OxmlElement("w:tblHeader")
        th.set(qn("w:val"), "true")
        trpr.append(th)
        for row in rows:
            cells = t.add_row().cells
            for i, value in enumerate(row):
                cells[i].width = Cm(widths[i])
                cells[i].text = ""
                cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                para = cells[i].paragraphs[0]
                para.paragraph_format.space_after = Pt(0)
                para.paragraph_format.line_spacing = 1.0
                self._rich(para, str(value), size=size)
        spacer = self.doc.add_paragraph()
        spacer.paragraph_format.space_after = Pt(4)
        spacer.paragraph_format.line_spacing = 1.0
        return t

    def equation(self, text, number=None):
        t = self.doc.add_table(rows=1, cols=2)
        t.autofit = False
        no_borders(t)
        c0, c1 = t.rows[0].cells
        c0.width, c1.width = Cm(14.0), Cm(2.0)
        para = c0.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.space_after = Pt(0)
        set_font(para.add_run(text), name="Cambria Math", size=11.5)
        if number:
            p1 = c1.paragraphs[0]
            p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            set_font(p1.add_run(f"({number})"), size=11.5)
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(0)
        sp.paragraph_format.line_spacing = 0.8

    def code(self, text, size=8.5):
        t = self.doc.add_table(rows=1, cols=1)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        table_borders(t, color="BBBBBB")
        cell = t.rows[0].cells[0]
        cell.width = Cm(16.0)
        shade(cell, "F4F4F4")
        cell.text = ""
        lines = text.rstrip("\n").split("\n")
        for i, line in enumerate(lines):
            para = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
            para.paragraph_format.space_after = Pt(0)
            para.paragraph_format.line_spacing = 1.0
            set_font(para.add_run(line if line else " "), name=MONO, size=size)
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(2)
        sp.paragraph_format.line_spacing = 1.0

    def toc(self, instr, placeholder):
        para = self.doc.add_paragraph()
        para.paragraph_format.line_spacing = 1.15
        field_run(para, instr, placeholder=placeholder, size=11)

    def save(self, path):
        self.doc.save(path)


# =========================================================================== #
# source helpers
# =========================================================================== #
def read_src(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def excerpt(rel, start_pattern, end_pattern=None, max_lines=60):
    lines = read_src(rel).splitlines()
    start = next(i for i, line in enumerate(lines) if re.search(start_pattern, line))
    end = start + max_lines
    if end_pattern:
        for j in range(start + 1, min(len(lines), start + 400)):
            if re.search(end_pattern, lines[j]):
                end = j + 1
                break
    return "\n".join(lines[start:end])


def count_lines(rel_dir, exts):
    total, files = 0, 0
    for base, _dirs, names in os.walk(os.path.join(ROOT, rel_dir)):
        for n in names:
            if n.endswith(exts):
                files += 1
                with open(os.path.join(base, n), encoding="utf-8", errors="ignore") as fh:
                    total += sum(1 for _ in fh)
    return files, total


# =========================================================================== #
# content
# =========================================================================== #
def cover(r: Report):
    p = r.p("", after=0)
    r.p(TITLE, size=18, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=24, spacing=1.2)
    r.p("A PROJECT REPORT for", size=13, align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
    r.p(f"Course Code: {COURSE_CODE}", size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    r.p(f"Course Title: {COURSE_TITLE} (Section {SECTION})", size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=24)
    r.p("Submitted by", size=12, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=8)
    t = r.doc.add_table(rows=1, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_borders(t)
    for i, h in enumerate(("Register Number", "Student Name")):
        c = t.rows[0].cells[i]
        c.width = Cm(6.0)
        c.text = ""
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(c.paragraphs[0].add_run(h), size=12, bold=True)
    for reg, name in MEMBERS:
        cells = t.add_row().cells
        for i, v in enumerate((reg, name)):
            cells[i].width = Cm(6.0)
            cells[i].text = ""
            cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_font(cells[i].paragraphs[0].add_run(v), size=12)
    r.p(f"{TEAM_NAME} ({TEAM_NUMBER})", size=11, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, before=6,
        after=18)
    r.p("in partial fulfillment for the award of the degree of", size=12, italic=True,
        align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
    for line in ("BACHELOR OF TECHNOLOGY", "IN", DEGREE.upper()):
        r.p(line, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    r.p("", after=6)
    for line in (SCHOOL.upper(), "AMRITA VISHWA VIDYAPEETHAM",
                 "BENGALURU 560 035"):
        r.p(line, size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    r.p("December 2026", size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, before=8)
    _ = p


def front_matter(r: Report):
    # Certificate
    r.unnumbered_heading("CERTIFICATE")
    r.p(SCHOOL.upper(), bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
        after=2)
    r.p("AMRITA VISHWA VIDYAPEETHAM", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=18)
    names = ", ".join(f"{n} ({reg})" for reg, n in MEMBERS)
    r.p(f"This is to certify that the project report entitled **“{TITLE}”** submitted by {names} "
        f"in partial fulfillment of the requirements for the course **{COURSE_CODE} – {COURSE_TITLE}** of "
        f"the degree of Bachelor of Technology in {DEGREE} is a bona fide record of the work carried out by "
        f"them under our guidance and supervision at {SCHOOL}, during the academic year 2026–2027.",
        indent_first=True)
    r.p("", after=60)
    t = r.doc.add_table(rows=2, cols=3)
    no_borders(t)
    blocks = [(FACULTY[0], "Course Faculty"), (FACULTY[1], "Course Faculty"),
              ("____________________", "Chairperson, Dept. of CSE")]
    aligns = (WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT)
    for j, block in enumerate(blocks):
        for i in range(2):
            c = t.rows[i].cells[j]
            c.text = ""
            c.paragraphs[0].alignment = aligns[j]
            set_font(c.paragraphs[0].add_run(block[i]), size=12, bold=(i == 0))
    r.p("", after=40)
    r.p("Evaluated on: ____________________", after=30)
    t = r.doc.add_table(rows=1, cols=2)
    no_borders(t)
    for j, txt in enumerate(("Internal Examiner", "External Examiner")):
        c = t.rows[0].cells[j]
        c.text = ""
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.RIGHT
        set_font(c.paragraphs[0].add_run(txt), size=12, bold=True)

    # Declaration
    r.unnumbered_heading("DECLARATION")
    r.p(f"We hereby declare that the project report entitled **“{TITLE}”** submitted to {SCHOOL}, "
        f"Amrita Vishwa Vidyapeetham, in partial fulfillment of the requirements for the course "
        f"{COURSE_CODE} – {COURSE_TITLE}, is a record of original work carried out by us under the "
        f"guidance of {FACULTY_TEXT}. The software, experiments and results "
        "reported here were produced by us; all external sources, libraries, datasets and published works "
        "used are acknowledged and cited in the References. This report has not been submitted, in part or "
        "in full, for the award of any other degree, diploma or course credit.", indent_first=True)
    r.p("Place: Bengaluru", before=24, after=2)
    r.p("Date: ____________________", after=30)
    t = r.doc.add_table(rows=1 + len(MEMBERS), cols=3)
    table_borders(t)
    for j, h in enumerate(("Register Number", "Student Name", "Signature")):
        c = t.rows[0].cells[j]
        c.text = ""
        set_font(c.paragraphs[0].add_run(h), size=11, bold=True)
        shade(c, "D9E2F3")
    for i, (reg, n) in enumerate(MEMBERS, start=1):
        for j, v in enumerate((reg, n, "")):
            c = t.rows[i].cells[j]
            c.text = ""
            set_font(c.paragraphs[0].add_run(v), size=11)
        t.rows[i].height = Cm(1.0)

    # Acknowledgement
    r.unnumbered_heading("ACKNOWLEDGEMENT")
    r.body(
        f"We express our sincere gratitude to the leadership of Amrita Vishwa Vidyapeetham and of {SCHOOL}, "
        "for providing the academic environment and resources "
        "that made this project possible.",
        f"We are deeply thankful to our course faculty, {FACULTY_TEXT}, for the guidance, technical feedback "
        "and encouragement given throughout the project, and in particular for pushing us to measure the "
        "system honestly rather than demonstrate it only on favourable inputs.",
        "We thank the Chairperson and the faculty members of the department for their support, and our "
        "classmates and the riders who tried early builds of the application and reported where it failed "
        "on real roads.",
        "We also acknowledge the open-source communities behind Whisper and whisper.cpp, React Native and "
        "Expo, and scikit-learn, and the Spotify Web API, on which this work is built.",
    )
    r.p(f"{TEAM_NAME} ({TEAM_NUMBER})", bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT, before=24)

    # Abstract
    r.unnumbered_heading("ABSTRACT")
    hy = A["hybrid"]
    rl = A["rule"]
    ml = A["ml"]
    r.body(
        "Motorcycle riders cannot safely use a touch screen, yet commodity voice assistants fail in exactly "
        "the conditions a rider faces: wind, engine and traffic noise, a phone inside a jacket, and no "
        "free hand to press a wake button. This project presents **VoiceRiders**, an Android/iOS application "
        "(React Native, Expo SDK 57) that lets a rider control Spotify playback entirely by voice. The work "
        "treats the problem as a *spoken language understanding* task under heavy noise: the goal is not a "
        "perfect transcript but the correct action, and a refusal to act when the system is unsure.",
        "The implemented pipeline runs on the phone: an adaptive energy-based voice activity detector "
        "isolates utterances; an on-device Whisper model (whisper.cpp through whisper.rn) transcribes them "
        "with a command-biasing prompt; a text normaliser rewrites numbers, synonyms and phrasing; a hybrid "
        "intent classifier fuses a TF-IDF + logistic-regression model with a rule and fuzzy-similarity "
        "scorer; entity extractors recover song titles, artists and volume amounts; a fuzzy matcher "
        "(Levenshtein, Jaro–Winkler and Soundex) repairs recognition errors; and a confidence engine "
        "blends intent, fuzzy, ASR and context evidence into one score that decides between executing the "
        "command and staying silent. An Adaptive Audio module adjusts volume to ambient noise with hysteresis.",
        f"The classifier was trained on a purpose-built dataset of {N_UTT} labelled commands across "
        f"{EXP['dataset']['intents']} intents, including deliberately corrupted ASR-style variants. Over "
        f"{N_RUNS} independent stratified 70/30 splits, the rule-based scorer reached "
        f"{f3(rl['accuracy']['mean'])} ± {f3(rl['accuracy']['std'])} accuracy, the ML model alone "
        f"{f3(ml['accuracy']['mean'])} ± {f3(ml['accuracy']['std'])}, and the shipped hybrid "
        f"{f3(hy['accuracy']['mean'])} ± {f3(hy['accuracy']['std'])}. Hyper-parameter sweeps show that a "
        "lower ML weight in the fusion and character n-gram features would each raise accuracy to about "
        "0.86, which we report as concrete next steps. On paired noisy transcripts, word error rate rose to "
        f"{f3(WER['engine']['wer'])} under engine noise, yet the intended command was recovered in every "
        "case. Selective prediction analysis shows that the confidence gate trades coverage for "
        "precision as designed. The results support the central claim: robustness for riders comes from "
        "the combination of normalisation, fuzzy recovery, context and a calibrated refusal, not from any "
        "single classifier.",
    )
    kw = r.p("**Keywords:** spoken language understanding, intent classification, automatic speech "
             "recognition, Whisper, voice activity detection, fuzzy string matching, confidence estimation, "
             "TF-IDF, logistic regression, mobile NLP.", before=6)
    _ = kw

    # Lists
    r.unnumbered_heading("TABLE OF CONTENTS")
    r.toc('TOC \\o "1-2" \\h \\z \\u', "Right-click and choose Update Field to build the table of contents.")
    r.unnumbered_heading("LIST OF FIGURES")
    r.toc('TOC \\h \\z \\c "Figure"', "Right-click and choose Update Field to build the list of figures.")
    r.unnumbered_heading("LIST OF TABLES")
    r.toc('TOC \\h \\z \\c "Table"', "Right-click and choose Update Field to build the list of tables.")

    r.unnumbered_heading("LIST OF ABBREVIATIONS")
    abbr = [
        ("API", "Application Programming Interface"), ("ASR", "Automatic Speech Recognition"),
        ("CNG", "Continuous Native Generation (Expo)"), ("dBFS", "Decibels relative to Full Scale"),
        ("EAS", "Expo Application Services"), ("F1", "Harmonic mean of precision and recall"),
        ("GGML", "Tensor library / model format used by whisper.cpp"), ("IDF", "Inverse Document Frequency"),
        ("LR", "Logistic Regression"), ("ML", "Machine Learning"), ("NLP", "Natural Language Processing"),
        ("NLU", "Natural Language Understanding"), ("OAuth", "Open Authorization"),
        ("PCM", "Pulse-Code Modulation"), ("PKCE", "Proof Key for Code Exchange (RFC 7636)"),
        ("RMS", "Root Mean Square"), ("SLU", "Spoken Language Understanding"),
        ("TF-IDF", "Term Frequency – Inverse Document Frequency"), ("TTS", "Text-to-Speech"),
        ("UI / UX", "User Interface / User Experience"), ("VAD", "Voice Activity Detection"),
        ("WER", "Word Error Rate"),
    ]
    r.table(["Abbreviation", "Expansion"], abbr, [4.0, 12.0], size=11)


# --------------------------------------------------------------------------- #
def chapter1(r: Report):
    r.chapter(1, "Introduction")
    r.h2("1.1 Introduction to the Problem Domain")
    r.body(
        "Spoken language understanding (SLU) is the part of natural language processing that turns speech "
        "into a structured meaning a program can act on: an *intent* (what the user wants) and *entities* or "
        "*slots* (the arguments, such as a song name or a volume level) [26]. Voice assistants on phones and "
        "in cars are the best-known SLU products. They are typically built as a cascade: voice activity "
        "detection (VAD) finds speech, automatic speech recognition (ASR) produces text, and a natural "
        "language understanding (NLU) component maps the text to an intent and its slots [11], [12].",
        "This project applies that cascade to a domain where every stage is stressed at once: controlling "
        "music while riding a motorcycle. The rider's speech competes with wind buffeting, engine harmonics "
        "and traffic; the phone is often in a pocket or tank bag; the command vocabulary is small but the "
        "song names are open-ended and frequently not English words; and the cost of a wrong action (a "
        "sudden jump to full volume, or skipping the track the rider just asked for) is higher than the cost "
        "of doing nothing.",
    )
    r.h2("1.2 Background and Motivation")
    r.body(
        "Interacting with a phone while operating a vehicle is a well-documented source of distraction: "
        "even hands-free phone conversations measurably degrade driving performance in simulator studies "
        "[25]. For a rider, looking down and touching a screen is worse still, because both hands are needed "
        "for the controls. Voice is the natural channel, but the dominant assistants assume a quiet room, a "
        "wake word, and an always-on internet connection.",
        "Recent progress makes a better design possible. Large weakly supervised ASR models such as Whisper "
        "are markedly more robust to noise and accents than earlier systems [1], and quantised ports such as "
        "whisper.cpp run them on a phone CPU [2]. Lightweight NLU techniques (TF-IDF features with linear "
        "classifiers [16], [17]) are accurate on small command vocabularies and cheap enough to evaluate in "
        "a JavaScript runtime. What remains is engineering the stages so that the errors of one are absorbed "
        "by the next, which is the motivation for this work.",
    )
    r.h2("1.3 Problem Statement")
    r.p("*Design, implement and evaluate a mobile spoken-language-understanding system that lets a "
        "motorcycle rider control music playback hands-free in high ambient noise, such that (i) spoken "
        "commands are mapped to the correct playback action even when the speech recogniser makes errors, "
        "and (ii) the system declines to act, rather than guessing, when its evidence is insufficient.*",
        indent_first=False)
    r.p("Conventional approaches fall short in three ways that this project addresses:")
    r.bullets([
        "**Exact keyword matching** fails as soon as ASR corrupts a word (“increse volum”, "
        "“paws the music”).",
        "**Cloud assistants** need a network connection and send audio off the device, which is unreliable "
        "on highways and undesirable for privacy.",
        "**Classifiers that always output their best guess** have no mechanism to say “I am not sure”, "
        "so noise turns into wrong actions instead of no action.",
    ])
    r.h2("1.4 Project Objectives")
    r.p("The project set the following measurable objectives:")
    r.bullets([
        "**O1 – Intent accuracy:** reach at least 0.80 held-out accuracy and 0.75 macro F1 on a 10-class "
        "command dataset that includes ASR-corrupted utterances, averaged over multiple random splits.",
        "**O2 – Noise robustness:** recover the intended command from noisy ASR transcripts with word "
        "error rates of 0.4–0.7 (wind, engine, traffic) in at least 90% of cases.",
        "**O3 – Safe refusal:** provide a confidence score whose threshold measurably trades coverage "
        "for accuracy, so that accepted commands are more accurate than the classifier's raw output.",
        "**O4 – On-device operation:** run VAD, ASR and NLU on the phone with no audio leaving the "
        "device; the only network traffic is the Spotify Web API.",
        "**O5 – Usable product:** deliver an installable Android application with Spotify sign-in, "
        "Ride Mode, Adaptive Audio and settings, built with Expo and EAS.",
    ], numbered=True)
    r.h2("1.5 Scope of the Project")
    r.body(
        "In scope: English voice commands for playback control (play, pause, resume, stop, next, previous, "
        "increase/decrease volume, set volume to a value, and play a named song optionally by a named "
        "artist); on-device ASR; the NLU pipeline; confidence-gated execution; Spotify integration through "
        "the official Web API with PKCE authorisation [30], [32]; and noise-adaptive volume.",
        "Out of scope: wake-word detection (the rider starts Ride Mode once, and the VAD replaces the wake "
        "word), languages other than English, acoustic noise suppression on the waveform, full "
        "conversational dialogue, and Bluetooth helmet-intercom integration beyond what the operating system "
        "routes automatically. Spotify Premium is required by Spotify for playback control.",
    )
    r.p("Expected outcomes: a working application, a reproducible training and evaluation harness, "
        "and a quantitative account of where the system succeeds and fails.")
    r.h2("1.6 Proposed Solution – Overview")
    r.p("VoiceRiders implements a ten-stage pipeline (Figure 1). Each stage is small and testable on its "
        "own, and each is designed to tolerate the errors of the stage before it.")
    r.figure(os.path.join(MANUAL_ASSETS, "fig_workflow.png"), 15.5,
             "VoiceRiders pipeline for one spoken command, from microphone to music")
    r.bullets([
        "**VAD** passes only speech segments to the recogniser, with an adaptive noise floor.",
        "**Whisper ASR** runs on the phone and is primed with the command vocabulary.",
        "**Normalisation** rewrites spoken numbers, synonyms and phrasings into canonical text.",
        "**Hybrid intent classification** fuses a statistical model with curated vocabulary.",
        "**Entity extraction and fuzzy matching** recover song titles, artists and amounts from corrupted text.",
        "**Context and confidence** check that the command makes sense now and is certain enough to execute.",
        "**Dispatcher** maps the decided intent to exactly one Spotify action and a short spoken reply.",
    ])
    r.h2("1.7 Organization of the Report")
    r.body(
        "Chapter 2 reviews prior work in speech recognition, voice activity detection, intent "
        "classification, string similarity and confidence estimation, and identifies the gap this project "
        "fills. Chapter 3 formulates the problem as a pipeline of mappings with explicit inputs, outputs, "
        "states and decision rules. Chapter 4 presents the methodology and the mathematics of each "
        "algorithm. Chapter 5 describes the system design and implementation. Chapter 6 defines the "
        "experimental setup, and Chapter 7 reports and interprets the results. Chapter 8 concludes and "
        "outlines future work. Appendices contain source code, configuration, additional results, "
        "screenshots and team contributions.",
    )


# --------------------------------------------------------------------------- #
LIT = [
    ("Radford et al. [1], 2023", "Noise- and accent-robust speech recognition",
     "Whisper: encoder–decoder Transformer trained on 680k h of weakly supervised audio",
     "Strong zero-shot robustness across domains and noise without fine-tuning",
     "Large models are slow on phones; may hallucinate text on non-speech audio"),
    ("Graves et al. [7], 2013", "Acoustic modelling for ASR",
     "Deep bidirectional LSTM RNNs with CTC / transducer training",
     "Record phoneme error rate on TIMIT; end-to-end sequence training",
     "Evaluated on clean read speech; needs large compute"),
    ("Hannun et al. [8], 2014", "Scaling end-to-end ASR",
     "Deep Speech: RNN trained end-to-end with CTC and data augmentation",
     "Improved accuracy in noisy conditions through synthetic noise augmentation",
     "Large data and GPU requirements; no on-device deployment"),
    ("Li et al. [34], 2014", "Noise-robust ASR (survey)",
     "Taxonomy of feature-, model- and compensation-based methods",
     "Robustness requires handling noise at several levels of the system",
     "Survey; predates large end-to-end models"),
    ("Barker et al. [10], 2015", "ASR in real everyday noise",
     "CHiME-3 dataset and baselines recorded in bus, café, street and pedestrian areas",
     "Real noisy environments remain much harder than simulated noise",
     "Tablet microphone array; not a vehicle or helmet setting"),
    ("Sohn et al. [3], 1999", "Voice activity detection",
     "Statistical likelihood-ratio test with Gaussian models of speech and noise",
     "Reliable VAD at low SNR versus energy thresholds",
     "Assumes stationary noise; parameter estimation per frame"),
    ("Ramírez et al. [4], 2004", "VAD in noise",
     "Long-term spectral divergence over several frames",
     "More robust speech/non-speech decisions in non-stationary noise",
     "Added latency from the long-term window"),
    ("Boll [6], 1979", "Speech enhancement",
     "Spectral subtraction of an estimated noise spectrum",
     "Simple, effective noise reduction for stationary noise",
     "Musical-noise artefacts; noise estimate unreliable when noise changes (wind)"),
    ("Hemphill et al. [11], 1990", "Benchmark for spoken language understanding",
     "ATIS corpus of spoken flight queries with intent and slot labels",
     "Established the intent + slot formulation of SLU",
     "Single narrow domain; clean, scripted conditions"),
    ("Liu and Lane [12], 2016", "Joint intent detection and slot filling",
     "Attention-based encoder–decoder RNN",
     "Joint modelling improves both intent accuracy and slot F1 on ATIS",
     "Requires thousands of labelled utterances; trained on clean text"),
    ("Chen et al. [13], 2019", "Joint intent and slot filling",
     "Fine-tuned BERT with a joint classification head",
     "State-of-the-art intent accuracy on ATIS and Snips",
     "Model size and latency are large for a phone JS runtime"),
    ("Coucke et al. [14], 2018", "Private on-device voice assistant",
     "Snips platform: embedded ASR + NLU (intent classifier + CRF slot filler)",
     "Shows that on-device SLU can rival cloud services for constrained domains",
     "Commercial platform; not evaluated in vehicle-level noise"),
    ("Larson et al. [15], 2019", "Out-of-scope query detection",
     "CLINC150 dataset; thresholding classifier confidence",
     "Classifiers that always answer perform poorly on out-of-scope inputs",
     "Text only; does not model ASR errors"),
    ("Salton and Buckley [16], 1988", "Term weighting for text retrieval",
     "Systematic comparison of TF-IDF weighting schemes",
     "TF-IDF with length normalisation is a strong, cheap text representation",
     "Bag-of-words; ignores word order beyond n-grams"),
    ("Joulin et al. [17], 2017", "Efficient text classification",
     "fastText: averaged word/n-gram embeddings with a linear classifier",
     "Linear models with n-grams match deep models on many tasks at a fraction of the cost",
     "Needs more data than a command vocabulary provides"),
    ("Errattahi et al. [22], 2018", "Handling ASR errors downstream",
     "Review of ASR error detection and correction methods",
     "Post-recognition correction can recover meaning from erroneous transcripts",
     "Mostly evaluated on dictation, not command-and-control"),
    ("Guo et al. [23], 2017", "Confidence calibration",
     "Analysis of modern neural network calibration; temperature scaling",
     "Raw softmax scores are over-confident and need calibration",
     "Studied on image classification; single-model scores only"),
    ("Hendrycks and Gimpel [24], 2017", "Detecting misclassified inputs",
     "Maximum softmax probability as a baseline confidence score",
     "Thresholding confidence separates correct from wrong predictions reasonably well",
     "Baseline only; sensitive to calibration"),
]


def chapter2(r: Report):
    r.chapter(2, "Literature Review")
    r.h2("2.1 Overview of Existing Approaches")
    r.body(
        "Voice control systems are built from four families of techniques, and the literature for each is "
        "largely separate: (i) speech detection and recognition, (ii) speech enhancement and noise "
        "robustness, (iii) intent classification and slot filling, and (iv) approximate string matching and "
        "confidence estimation. Commercial assistants (Google Assistant, Siri, Alexa) integrate all four but "
        "are closed, cloud-dependent and tuned for quiet environments. Academic work, in contrast, usually "
        "evaluates each component in isolation and on clean, scripted data.",
        "This chapter reviews eighteen representative works across these families (Table 2), then contrasts "
        "rule-based, statistical and neural approaches, and identifies the gap that VoiceRiders addresses.",
    )
    r.h2("2.2 Review of Relevant Research Papers")
    r.h3("2.2.1 Speech recognition")
    r.body(
        "Graves et al. [7] showed that deep recurrent networks trained end to end outperform hybrid HMM "
        "systems on phoneme recognition, and Hannun et al. [8] scaled this to Deep Speech, using synthetic "
        "noise augmentation to improve robustness. Radford et al. [1] trained Whisper on 680,000 hours of "
        "weakly supervised multilingual audio and showed that scale and diversity of training data give "
        "robustness that earlier models obtained only through domain-specific fine-tuning. whisper.cpp [2] "
        "re-implements Whisper inference in C/C++ with quantised weights, which is what makes on-phone "
        "recognition practical, and whisper.rn [35] exposes it to React Native. Li et al. [34] survey the "
        "older noise-robust ASR literature and conclude that robustness must be handled at several levels; "
        "the CHiME-3 challenge [10] confirmed that real noisy environments remain much harder than "
        "simulated ones.",
    )
    r.h3("2.2.2 Voice activity detection and noise")
    r.body(
        "Sohn et al. [3] formulated VAD as a likelihood-ratio test between speech and noise models; Ramírez "
        "et al. [4] improved robustness in non-stationary noise using long-term spectral divergence. Neural "
        "VADs such as Silero VAD [5] are now common. Spectral subtraction [6] removes an estimate of the "
        "noise spectrum before recognition, but it presumes the noise can be estimated during pauses, which "
        "breaks down for gusting wind on a moving motorcycle.",
    )
    r.h3("2.2.3 Intent classification and slot filling")
    r.body(
        "The ATIS corpus [11] established the intent-plus-slots formulation of SLU. Liu and Lane [12] "
        "modelled intent and slots jointly with attention-based RNNs, and Chen et al. [13] did so with BERT, "
        "reaching very high accuracy on ATIS and Snips. Coucke et al. [14] showed with the Snips platform "
        "that a private, embedded SLU stack can be competitive for constrained domains. Larson et al. [15] "
        "demonstrated that classifiers trained only on in-scope intents handle out-of-scope queries badly "
        "unless a rejection mechanism is added. Classical text classification [16], [17], [18] shows that "
        "TF-IDF or n-gram features with a linear model remain strong when data are limited.",
    )
    r.h3("2.2.4 String similarity, ASR error recovery and confidence")
    r.body(
        "Levenshtein distance [19] counts the insertions, deletions and substitutions between two strings; "
        "Jaro–Winkler similarity [20] rewards shared prefixes and is well suited to short names; Soundex [21] "
        "encodes words by how they sound. Errattahi et al. [22] review the detection and correction of ASR "
        "errors after recognition. For deciding when to trust a prediction, Hendrycks and Gimpel [24] use "
        "the maximum softmax probability as a baseline, and Guo et al. [23] show that such scores are often "
        "over-confident and need calibration.",
    )
    r.h2("2.3 Traditional Rule-Based and Statistical NLP Approaches")
    r.body(
        "Command-and-control systems have traditionally used **grammars or keyword spotting**: the "
        "transcript is matched against a fixed list of phrases. These are transparent, need no training "
        "data and are precise on in-vocabulary input, but they are brittle to paraphrase and to recognition "
        "errors. **Statistical text classifiers** (Naive Bayes, logistic regression or SVMs over bag-of-words "
        "or TF-IDF features [16], [28]) generalise to unseen phrasings from labelled examples, are small and "
        "fast, and produce probability-like scores; their weakness is that unseen tokens, which is exactly "
        "what ASR corruption produces, carry no information. **Approximate string matching** [19], [20], [21] "
        "bridges the two by scoring how close a corrupted word is to a known one.",
    )
    r.h2("2.4 Neural and End-to-End SLU Approaches")
    r.body(
        "Neural approaches dominate current benchmarks. Recurrent and attention models [12] and pre-trained "
        "Transformers [13] learn intent and slot representations jointly, and end-to-end SLU models map audio "
        "directly to intents without an explicit transcript. These methods need thousands of labelled "
        "examples per domain, are hundreds of megabytes in size, and are usually evaluated on clean text, "
        "so their advantage on a ten-intent command set recorded in wind is unproven. The ASR stage is the "
        "exception: there, the large pre-trained model (Whisper [1]) is clearly the right choice, because "
        "it brings robustness that a small project could not train itself.",
    )
    r.h2("2.5 Review of Selected Algorithms")
    r.table(
        ["Algorithm", "Role in VoiceRiders", "Why selected"],
        [
            ["Energy VAD with adaptive noise floor", "Find utterances in the microphone stream",
             "About 30 arithmetic operations per 30 ms frame; adapts to the current noise level; replaceable"],
            ["Whisper (base.en / tiny.en) via whisper.cpp", "Speech → text on the phone",
             "Best available noise robustness [1]; offline; prompt-biasable toward command words"],
            ["TF-IDF + multinomial logistic regression", "Statistical intent classifier",
             "Accurate with little data; weights export to JSON and run in plain TypeScript"],
            ["Keyword containment + fuzzy phrase similarity", "Rule scorer fused with the ML model",
             "Keeps curated phrasings sharp and handles corrupted tokens unseen in training"],
            ["Levenshtein, Jaro–Winkler, Soundex", "Token similarity in fuzzy matching and song search",
             "Complementary: edit distance, prefix similarity and phonetic similarity"],
            ["Weighted evidence fusion + threshold", "Confidence engine and execute/reject decision",
             "Interpretable, tunable, and allows explicit penalties for dangerous ambiguity"],
        ],
        [4.4, 4.8, 6.8], text="Algorithms selected for each stage of the pipeline", size=9.5,
    )
    r.h2("2.6 Comparative Analysis of Existing Methods")
    r.p("Table 2 summarises the reviewed literature, the method used, the key findings and the limitations "
        "relevant to a rider's use case.")
    r.table(["Reference", "Problem addressed", "Method / algorithm", "Key findings", "Limitations"],
            [list(row) for row in LIT], [2.6, 3.0, 3.6, 3.6, 3.2],
            text="Comparative literature review", size=8.5)
    r.h2("2.7 Research Gap and Project Motivation")
    r.body(
        "The reviewed work treats speech recognition, intent classification and the downstream action as "
        "separate problems, each evaluated on its own metric (WER, intent accuracy). Three gaps follow:",
    )
    r.bullets([
        "**No end-to-end measure of command recovery under noise.** A high WER does not imply a wrong "
        "action if later stages can repair it; this is rarely measured.",
        "**Little attention to refusal.** Most intent classifiers always output an intent. For a rider, "
        "“do nothing” is often the correct output [15], [24].",
        "**No open, on-device solution for the riding context.** Embedded SLU exists [14], but not combined "
        "with modern robust ASR, open-vocabulary song names, and vehicle-level noise.",
    ])
    r.p("VoiceRiders addresses these gaps by joining the stages into one pipeline in which each stage is "
        "designed to absorb the errors of the previous one, measuring command recovery directly, and gating "
        "every action on a confidence score.")


# --------------------------------------------------------------------------- #
def chapter3(r: Report):
    r.chapter(3, "Problem Formulation and NLP Pipeline Modelling")
    r.p("*Note on mapping to the course template:* the template's Chapter 3 formulates a Markov Decision "
        "Process. VoiceRiders does not learn by trial and error from a reward signal; it is a supervised NLP "
        "pipeline with a decision rule. This chapter therefore gives the equivalent formulation for that "
        "setting: the operating environment, the components that make decisions, the input and output "
        "spaces, the scoring function that drives the decision, the state that persists between commands, "
        "and the conditions that start and end each interaction.", size=11)
    r.h2("3.1 Description of the Problem Environment")
    r.body(
        "The system runs on an Android or iOS phone carried by the rider, typically in a jacket pocket or a "
        "tank bag, with audio routed to a helmet headset or the phone speaker. The acoustic environment is "
        "non-stationary: wind noise rises with speed and changes with head position, engine noise is "
        "harmonic and tied to RPM, traffic adds horns and passing vehicles, and the music itself leaks into "
        "the microphone. The rider speaks short imperative commands, often without a preceding pause, and "
        "cannot look at the screen to confirm what was understood.",
        "The external system is Spotify: the rider's own account, an active playback device (normally the "
        "same phone), the rider's playlists, and the Spotify search catalogue. All actions are executed "
        "through the Spotify Web API [32].",
    )
    r.h2("3.2 Identification of System Components and Environment")
    r.table(
        ["Element", "In VoiceRiders"],
        [
            ["Decision-making component", "The NLP engine: hybrid intent classifier + confidence engine + "
             "command dispatcher (src/nlp)"],
            ["Environment", "The rider and the acoustic surroundings (input side); Spotify playback and the "
             "phone's audio output (action side)"],
            ["Observation", "A VAD-segmented utterance of mono PCM audio, its ASR transcript and ASR confidence"],
            ["Persistent state", "Application context: connection, playlist, playback state, current track, "
             "volume, Ride Mode and Adaptive Audio flags, last transcript and intent"],
            ["Action", "One of the intents dispatched to Spotify, or “stay silent” (reject)"],
            ["Feedback", "Spotify's new playback state; a short spoken confirmation; the UI card"],
        ],
        [4.5, 11.5], text="System components and environment", size=10,
    )
    r.h2("3.3 Formal Formulation of the Pipeline")
    r.p("Let *a* be an utterance (audio samples) and *c* the current application context. The system "
        "computes a sequence of mappings:")
    r.equation("x = ASR(a),   x̃ = N(x),   s = f(x, x̃),   e = E(x̃, ŷ)", 1)
    r.p("where *N* is the normaliser, *f* the hybrid classifier producing a score vector *s* over the "
        "intent set ℐ, ŷ = argmax *s* the predicted intent, and *E* the entity extractor. The context "
        "manager may rewrite the intent (for example PLAY → RESUME when a track is paused), and the "
        "confidence engine computes a scalar *C*. The final decision is")
    r.equation("π(a, c) = dispatch(ŷ, e)   if  C(s, e, x, c) ≥ τ,    otherwise  reject", 2)
    r.p("with threshold τ (0.60 by default, user-adjustable). The design goal is to maximise the number of "
        "correctly executed commands while keeping the number of wrongly executed commands near zero; a "
        "rejected valid command costs a repetition, whereas a wrong command costs a distraction.")
    r.table(
        ["Component", "Description in VoiceRiders"],
        [
            ["Decision-making component", "Hybrid classifier f, context manager and confidence engine"],
            ["Environment", "Rider + acoustic noise (input); Spotify + audio output (actions)"],
            ["Input (observation) X", "Utterance audio a → transcript x, ASR confidence, normalised text x̃"],
            ["Output space Y", "10 classifier labels (Table 5) + SET_VOLUME (pattern) + reject"],
            ["Scoring function C", "C = 0.45·intent + 0.25·fuzzy + 0.20·asr + 0.10·context, "
             "with caps and an ambiguity penalty (Section 3.6)"],
            ["State transition", "Context c updated by Spotify state and by each executed command (Section 3.7)"],
            ["Initial state", "Ride Mode started: context loaded, VAD listening, noise floor − 50 dBFS"],
            ["Terminal state", "Per utterance: executed or rejected; per session: Ride Mode exited"],
        ],
        [4.5, 11.5], text="Pipeline formulation table (counterpart of the MDP table)", size=10,
    )
    r.figure(os.path.join(ASSETS, "fig_interaction.png"), 15.5,
             "Environment interaction diagram: rider, noise, on-device NLP engine and Spotify")
    r.h2("3.4 Input Representation")
    r.body(
        "**Audio.** The microphone stream is down-mixed to mono 32-bit float PCM and processed in frames of "
        "about 30 ms. Each frame is summarised by its RMS level in dBFS, the only feature the VAD needs. When "
        "speech starts, a 300 ms pre-roll buffer is prepended so that the first phoneme is not clipped; the "
        "utterance is passed to ASR at 16 kHz.",
        "**Text.** The ASR transcript is normalised in a fixed order: lower-casing, punctuation removal, "
        "phrase rewrites (for example “turn it up”), conversion of spoken numbers and ordinals to "
        "digits (“the seventh one” → 7), stop-word removal and synonym mapping to canonical tokens. "
        "The lexicon is stored in JSON and shared between the TypeScript app and the Python training "
        "harness, which prevents train/serve skew.",
        "**Features.** For the ML model, the raw lower-cased text is represented as a TF-IDF vector over "
        "unigrams and adjacent bigrams with L2 normalisation (Section 4.3). For the rule scorer and fuzzy "
        "matcher, the canonical token sequence is used.",
    )
    r.h2("3.5 Output (Intent) Space Definition")
    per = EXP["dataset"]["perIntent"]
    r.table(
        ["Intent", "Example utterances", "Action", "Train/test examples"],
        [
            ["INCREASE_VOLUME", "“volume up”, “make it louder”, “increse volum”",
             "Volume + step (or + n%)", per.get("INCREASE_VOLUME", "")],
            ["DECREASE_VOLUME", "“turn it down”, “quieter”", "Volume − step (or − n%)",
             per.get("DECREASE_VOLUME", "")],
            ["PLAY", "“play music”, “start playing”", "Start playback", per.get("PLAY", "")],
            ["PAUSE", "“pause”, “paws the music”", "Pause", per.get("PAUSE", "")],
            ["RESUME", "“resume”, “keep playing”", "Resume", per.get("RESUME", "")],
            ["NEXT_SONG", "“skip”, “next track”", "Skip to next", per.get("NEXT_SONG", "")],
            ["PREVIOUS_SONG", "“go back”, “last song”", "Previous track",
             per.get("PREVIOUS_SONG", "")],
            ["PLAY_SONG", "“play believer by imagine dragons”", "Search and play the named song",
             per.get("PLAY_SONG", "")],
            ["STOP", "“stop the music”", "Pause and end", per.get("STOP", "")],
            ["UNKNOWN", "chatter, wind fragments, unrelated speech", "Reject (never executed)",
             per.get("UNKNOWN", "")],
            ["SET_VOLUME*", "“set volume to 70”, “full volume”", "Absolute volume", "pattern"],
        ],
        [3.4, 6.0, 4.1, 2.5], text="Intent (output) space", size=9.5,
    )
    r.p("*SET_VOLUME is decided by a deterministic pattern, not by the classifier, because a misclassified "
        "absolute volume (a sudden 100% in the rider's ears) is the most harmful possible error. "
        "**Justification of the output space:** the nine actionable intents cover every playback control a "
        "rider needs without looking at the phone; an explicit UNKNOWN class gives the classifier a place "
        "to put non-commands, and the reject decision gives the system a way to decline even when the "
        "classifier is confused.", size=11)
    r.h2("3.6 Confidence (Scoring) Function Design and Justification")
    r.p("The decision in Equation (2) is driven by a confidence score that combines four sources of "
        "evidence, each in [0, 1]:")
    r.equation("C₀ = 0.45·s_intent + 0.25·s_fuzzy + 0.20·s_asr + 0.10·s_context", 3)
    r.bullets([
        "**s_intent** – the hybrid classifier's score for the top intent (Section 4.6).",
        "**s_fuzzy** – similarity of the canonical text to the closest known phrasing of that intent.",
        "**s_asr** – the recogniser's confidence (0.75 when the engine does not report one).",
        "**s_context** – plausibility of the intent in the current state (for example, “pause” when "
        "nothing is playing scores low).",
    ])
    r.p("Three adjustments encode the safety rules, giving the final score C:")
    r.equation("C = min(C₀, 0.30)  if  ŷ = UNKNOWN", 4)
    r.equation("C = 0.85·C₀  if  s₁ − s₂ < 0.10,  s₂ ≥ 0.25  and (ŷ₁, ŷ₂) confusable", 5)
    r.equation("C = min(C₀, 0.45)  if  ŷ = PLAY_SONG  and no song title was extracted", 6)
    r.body(
        "**Positive evidence** is the agreement of independent signals: a confident classifier, a close "
        "fuzzy match, a confident recogniser and a plausible context all raise C. **Negative evidence** is "
        "encoded as caps and penalties: an UNKNOWN intent can never reach the threshold; a near-tie between "
        "opposite intents (increase/decrease volume, next/previous, play/pause, pause/stop) is penalised "
        "because acting on a coin flip between opposites is worse than asking the rider to repeat; and a "
        "song request without a song name cannot be actioned.",
        "The weights reflect the reliability of each signal on this task: the intent score carries most "
        "information, fuzzy similarity is a strong independent check against ASR damage, ASR confidence is "
        "informative but not always reported, and context is a tie-breaker rather than a primary signal. "
        "The worked example below shows the arithmetic for a corrupted transcript.",
    )
    r.code(
        "(illustrative values)\n"
        "ASR transcript  : \"decrese volum\"            (ASR confidence 0.80)\n"
        "normalised      : \"decrease volume\"\n"
        "intent          : DECREASE_VOLUME             s_intent ≈ 0.66 (hybrid)\n"
        "fuzzy           : 0.93                        context : 1.00 (music playing)\n"
        "C0 = 0.45·0.66 + 0.25·0.93 + 0.20·0.80 + 0.10·1.00\n"
        "   = 0.297 + 0.233 + 0.160 + 0.100 = 0.790  ≥ 0.60  → execute")
    r.h2("3.7 State Transition Dynamics")
    r.body(
        "Between utterances, the system's state is the application context *c*. It changes in two ways: "
        "(i) after every executed command, the dispatcher updates the playback state, current track and "
        "volume from Spotify's response; (ii) Adaptive Audio changes the volume in small steps when the "
        "smoothed ambient level crosses a noise-zone boundary, subject to hysteresis and a cooldown.",
        "Context affects the next decision through two functions: a plausibility score (used in Equation 3) "
        "and an intent rewrite. For example, PLAY while a track is loaded but paused is rewritten to RESUME, "
        "so the track continues rather than restarting. Manual and adaptive volume changes compose: every "
        "voice command rebases the volume baseline from which Adaptive Audio applies its offset, so the "
        "automatic adjustment never undoes what the rider asked for.",
    )
    r.h2("3.8 Initial and Terminal State Definition")
    r.table(
        ["State", "Definition"],
        [
            ["Session initial state", "Spotify connected, Ride Mode started, context loaded from Spotify, VAD "
             "noise floor initialised at −50 dBFS and adapting, microphone streaming"],
            ["Utterance initial state", "VAD onset: frame energy ≥ noise floor + 8 dB for ≥ 150 ms; 300 ms "
             "pre-roll prepended"],
            ["Utterance terminal state", "VAD offset: energy < noise floor + 4 dB for 500 ms, or 4.5 s maximum "
             "length; then exactly one of: executed, rejected (low confidence), or failed (typed error such as "
             "SONG_NOT_FOUND, with a spoken explanation)"],
            ["Session terminal state", "Rider leaves the Ride Mode screen: microphone stopped, TTS cancelled, "
             "Adaptive Audio disabled"],
        ],
        [4.5, 11.5], text="Initial and terminal states", size=10,
    )
    r.h2("3.9 Interaction (Episode) Definition and Termination Conditions")
    r.body(
        "An *interaction* is one utterance processed from VAD onset to a decision. It always terminates: "
        "the VAD's maximum utterance length bounds the audio, ASR and NLU run once, and the dispatcher makes "
        "at most one Spotify request sequence. While an utterance is being processed, new speech is not "
        "dispatched, so commands cannot interleave. A *session* is the sequence of interactions between "
        "entering and leaving Ride Mode; it terminates only on the rider's action or a fatal error such as "
        "loss of Spotify authorisation.",
    )
    r.h2("3.10 Assumptions and Constraints")
    r.bullets([
        "Commands are spoken in English; song and artist names may be in any language and are matched "
        "phonetically against Spotify search results.",
        "The rider has a Spotify Premium account, which Spotify requires for playback control via the API.",
        "Noise is treated as an input condition to tolerate, not something removed from the waveform.",
        "The classifier dataset is small and partly synthetic (ASR-style corruptions written by the team); "
        "field recordings are a stated future step.",
        "The phone has enough CPU for whisper.cpp with a base or tiny English model (about 142 MB or 75 MB).",
        "Spotify Web API rate limits and the requirement for an HTTPS OAuth redirect (served by a small relay) "
        "are external constraints.",
    ])


# --------------------------------------------------------------------------- #
def chapter4(r: Report):
    r.chapter(4, "Proposed NLP Methodology")
    r.p("*Mapping to the template:* the template's Chapter 4 describes an RL algorithm. Here the same "
        "sections describe the learning algorithm (TF-IDF + logistic regression), the rule and fuzzy "
        "scorers it is fused with, and the decision mechanism, with the RL-specific concepts mapped to "
        "their supervised counterparts (policy → decision rule, value function → intent score, "
        "exploration–exploitation → the accept–reject trade-off).", size=11)
    r.h2("4.1 Overview of the Proposed Methodology")
    r.body(
        "The methodology rests on one idea: **recover meaning downstream instead of demanding a clean "
        "transcript upstream.** Rather than trying to remove wind noise from the waveform, the system "
        "accepts that ASR will make errors and invests in the stages after it: normalisation that collapses "
        "paraphrases, a classifier that generalises from examples, rules and fuzzy matching that handle "
        "corrupted tokens, context that resolves ambiguity, and a confidence gate that refuses to guess.",
    )
    r.h2("4.2 Selection and Justification of the Algorithms")
    r.bullets([
        "**Whisper for ASR** – the most noise-robust openly available recogniser [1]; whisper.cpp makes it "
        "run offline on a phone [2]; it accepts an initial prompt, which we use to bias decoding toward the "
        "command vocabulary.",
        "**TF-IDF + logistic regression for intents** – with roughly 120 training utterances, a linear "
        "model over sparse n-gram features is less prone to over-fitting than a neural model, trains in "
        "milliseconds, gives class probabilities, and its weights (vocabulary, IDF vector, coefficient "
        "matrix) can be exported to JSON and evaluated in TypeScript without a native ML runtime.",
        "**Rule and fuzzy scorer** – a curated phrase list per intent captures the commands the brief "
        "required exactly; fuzzy similarity extends it to corrupted spellings that never occur in the "
        "training set.",
        "**Linear score fusion and a threshold** – transparent, tunable per user, and easy to augment with "
        "explicit safety rules (Equations 4–6).",
    ])
    r.h2("4.3 Mathematical Foundation of the Algorithms")
    r.h3("4.3.1 TF-IDF representation")
    r.p("For a term t (a unigram or bigram) in utterance d, with N training utterances and df(t) the number "
        "containing t, scikit-learn's smoothed IDF and the TF-IDF weight are")
    r.equation("idf(t) = ln[(1 + N) / (1 + df(t))] + 1,     w(t, d) = tf(t, d) · idf(t)", 7)
    r.p("and the vector is L2-normalised: v = w / ‖w‖₂. The TypeScript implementation reproduces this "
        "transform exactly using the exported vocabulary and IDF vector.")
    r.h3("4.3.2 Multinomial logistic regression")
    r.p("For K intents with weight matrix W and bias b, the class probabilities are the softmax of the "
        "linear scores:")
    r.equation("P(y = k | v) = exp(wₖᵀv + bₖ) / Σⱼ exp(wⱼᵀv + bⱼ)", 8)
    r.p("Training minimises the class-weighted cross-entropy with L2 regularisation of strength 1/C:")
    r.equation("L(W, b) = − Σᵢ α_{yᵢ} log P(yᵢ | vᵢ) + (1 / 2C) ‖W‖²", 9)
    r.p("where α_k = n / (K · n_k) are “balanced” class weights that compensate for unequal class sizes. "
        "The optimiser is L-BFGS (scikit-learn default) with up to 5,000 iterations.")
    r.h3("4.3.3 String similarity")
    r.p("The Levenshtein distance lev(a, b) is the minimum number of single-character insertions, deletions "
        "and substitutions that transform a into b, computed by dynamic programming:")
    r.equation("D[i][j] = min( D[i−1][j] + 1,  D[i][j−1] + 1,  D[i−1][j−1] + [aᵢ ≠ bⱼ] )", 10)
    r.p("and is turned into a similarity 1 − lev(a, b) / max(|a|, |b|). Jaro similarity with m matching "
        "characters and t transpositions, and its Winkler extension with common-prefix length ℓ (≤ 4) and "
        "scaling p = 0.1, are")
    r.equation("sim_J = ⅓ ( m/|a| + m/|b| + (m − t)/m ),     sim_JW = sim_J + ℓ·p·(1 − sim_J)", 11)
    r.p("Token similarity takes the maximum of the orthographic measures and a phonetic match (Soundex "
        "codes equal), the latter trusted only when the two words differ in length by less than 30% "
        "(this prevents “blueberryeyes” and “believer”, which share the code B416, from matching). "
        "Phrase similarity averages the best token matches in both directions and damps by the length ratio:")
    r.equation("sim(A, B) = ½[avgₐ max_b s(a,b) + avg_b maxₐ s(a,b)] · (0.7 + 0.3·min(|A|,|B|)/max(|A|,|B|))", 12)
    r.h3("4.3.4 Word error rate")
    r.p("ASR quality is measured by the word-level Levenshtein distance between reference and hypothesis, "
        "decomposed into substitutions S, deletions D and insertions I, over a reference of N words:")
    r.equation("WER = (S + D + I) / N", 13)
    r.h2("4.4 System (Agent) Architecture")
    r.p("The NLP engine is a pure, synchronous function from transcript and context to a decision, with "
        "no I/O; all side effects live in the dispatcher and the Spotify layer. This separation makes every "
        "stage unit-testable and lets the Python harness mirror the same logic. Figure 3 shows the "
        "training-to-deployment workflow.")
    r.figure(os.path.join(ASSETS, "fig_training_pipeline.png"), 15.5,
             "Training, export and on-device inference workflow of the intent classifier")
    r.h2("4.5 Decision Rule (Policy) Representation")
    r.body(
        "The system's “policy” is the deterministic decision rule of Equation (2): execute the dispatcher "
        "action for the predicted intent and entities when C ≥ τ, otherwise reject. It is represented "
        "explicitly in code (confidenceEngine.ts and commandDispatcher.ts) rather than learned, because its "
        "safety properties (never execute UNKNOWN, penalise opposite-intent ties) must hold by construction. "
        "The only learned parameters are the classifier weights; the threshold τ is a user setting.",
    )
    r.h2("4.6 Intent Score Estimation (Hybrid Fusion)")
    r.p("The intent score that plays the role of a value estimate is the hybrid of the ML probability and "
        "the rule score for each intent k:")
    r.equation("sₖ = w·P_ML(k | x) + (1 − w)·S_rule(k | x̃),     w = 0.65", 14)
    r.p("where S_rule(k) is 0.95 if a multi-word phrase of intent k occurs verbatim in the canonical text, "
        "and otherwise the best fuzzy phrase similarity (Equation 12) to that intent's phrase list. The "
        "predicted intent is argmax sₖ, or UNKNOWN if the top score is below 0.2. The weight w is examined "
        "experimentally in Section 7.9.")
    r.h2("4.7 Accept–Reject Trade-off (counterpart of Exploration–Exploitation)")
    r.body(
        "In reinforcement learning, the exploration–exploitation dilemma balances acting on current "
        "knowledge against gathering more. The analogous trade-off here is between **coverage** (the "
        "fraction of utterances the system acts on) and **selective accuracy** (the fraction of executed "
        "actions that are correct). A low threshold τ acts on almost everything, including wrong guesses; "
        "a high threshold acts only when sure, at the cost of asking the rider to repeat. Three settings "
        "(Lenient 0.50, Default 0.60, Strict 0.75) expose this trade-off to the rider. Section 7.6 measures the curve.",
    )
    r.h2("4.8 Learning and Model Update Mechanism")
    r.body(
        "Learning is offline and supervised. New labelled utterances are appended to "
        "ml/data/commands.jsonl; train_intent_classifier.py fits the vectoriser and classifier on a "
        "stratified 70% split and exports model.json; evaluate_intent_classifier.py re-runs the exported "
        "weights in Python on the held-out 30% and compares them with the rule, fuzzy and hybrid "
        "approaches. The model.json file is bundled with the app and loaded at start-up. Because the same "
        "lexicon JSON files are read by both the app and the harness, an update to vocabulary changes both "
        "sides consistently. There is no on-device learning; the system does not adapt its weights to an "
        "individual rider (a stated limitation).",
    )
    r.h2("4.9 Hyper-parameter Selection")
    r.table(
        ["Hyper-parameter", "Value", "Significance"],
        [
            ["n-gram range", "(1, 2) words", "Bigrams capture “next song” vs “next”; trigrams add sparsity"],
            ["Token pattern", "\\b\\w+\\b", "Keeps one-letter tokens and digits (“play 7”)"],
            ["Regularisation C", "10", "Weak regularisation; data are small but clean"],
            ["Class weights", "balanced", "Compensates unequal class sizes (5–21 examples)"],
            ["Fusion weight w", "0.65", "Share of the ML probability in the hybrid score"],
            ["UNKNOWN floor", "0.20", "Top hybrid score below this → UNKNOWN"],
            ["Confidence weights", "0.45 / 0.25 / 0.20 / 0.10", "intent / fuzzy / ASR / context"],
            ["Ambiguity margin / penalty", "0.10 / ×0.85", "Penalise near-ties between opposite intents"],
            ["Execute threshold τ", "0.60 (0.50 / 0.75 options)", "Accept–reject trade-off; user-adjustable"],
            ["VAD start / end offset", "+8 dB / +4 dB", "Hysteresis around the adaptive noise floor"],
            ["VAD min speech / silence", "150 ms / 500 ms", "Ignore clicks; end of utterance"],
            ["Whisper model", "ggml-base.en (tiny.en option)", "Accuracy vs. latency and download size"],
        ],
        [4.3, 4.0, 7.7], text="Hyper-parameters of the NLP pipeline", size=9.5,
    )
    r.h2("4.10 Algorithmic Workflow and Pseudocode")
    r.code(
        "Algorithm 1  HANDLE-UTTERANCE(audio a, context c, threshold τ)\n"
        " 1: x, p_asr ← WHISPER(a, prompt = command vocabulary)\n"
        " 2: x̃ ← NORMALISE(x)            // numbers, synonyms, stop-words, rewrites\n"
        " 3: if SET-VOLUME-PATTERN(x̃) then return EXECUTE(SET_VOLUME, value)\n"
        " 4: P ← SOFTMAX(W · TFIDF(x) + b)          // ML probabilities\n"
        " 5: for each intent k: R[k] ← RULE-SCORE(x̃, phrases[k])\n"
        " 6: s[k] ← 0.65·P[k] + 0.35·R[k];  ŷ ← argmax s  (UNKNOWN if max s < 0.2)\n"
        " 7: ŷ ← CONTEXT-REWRITE(ŷ, c)                 // e.g. PLAY → RESUME when paused\n"
        " 8: e ← EXTRACT-ENTITIES(x̃, ŷ)                // title, artist, amount\n"
        " 9: C ← 0.45·s[ŷ] + 0.25·FUZZY(x̃, ŷ) + 0.20·p_asr + 0.10·CONTEXT-SCORE(ŷ, c)\n"
        "10: apply caps / penalty (UNKNOWN, ambiguity, missing title)\n"
        "11: if C ≥ τ then\n"
        "12:     result ← DISPATCH(ŷ, e)                // Spotify Web API call(s)\n"
        "13:     SPEAK(short confirmation);  UPDATE(c, result)\n"
        "14: else\n"
        "15:     stay silent; log reasons            // rider may repeat\n"
        "\n"
        "Algorithm 2  TRAIN-INTENT-MODEL(dataset D)\n"
        " 1: (D_tr, D_te) ← STRATIFIED-SPLIT(D, 0.7 / 0.3, seed)\n"
        " 2: V ← FIT-TFIDF(D_tr, ngrams = (1,2))\n"
        " 3: (W, b) ← argmin  weighted cross-entropy + ‖W‖² / 2C      // L-BFGS\n"
        " 4: EXPORT {vocab, idf, W, b, classes} → model.json\n"
        " 5: EVALUATE exported model, rules, fuzzy and hybrid on D_te", size=8.3)
    r.h2("4.11 Computational Complexity Analysis")
    r.table(
        ["Stage", "Time per utterance", "Notes"],
        [
            ["VAD", "O(F) per frame, F ≈ 480–1,440 samples", "Runs continuously; constant memory"],
            ["Whisper ASR", "Dominant cost; seconds on mid-range phones", "Runs only on VAD-confirmed speech"],
            ["Normalisation", "O(L) in transcript length L", "Regex and dictionary look-ups"],
            ["TF-IDF + LR", "O(L + K·nnz)", "K = 10 classes; sparse vector with few non-zeros"],
            ["Rule / fuzzy scorer", "O(P · L² · m²)", "P ≈ 100 phrases; words m ≤ 15 chars; sub-millisecond"],
            ["Song selection", "O(R · L² · m²)", "R ≤ 20 Spotify search results"],
            ["Training", "O(I · N · nnz)", "I L-BFGS iterations; < 1 s for N ≈ 120"],
        ],
        [3.6, 5.6, 6.8], text="Computational complexity of each stage", size=9.5,
    )
    r.p("Memory is dominated by the Whisper model (75–142 MB on disk); the intent model.json is a few "
        "tens of kilobytes. End-to-end latency is dominated by the VAD's 500 ms silence hangover and by ASR "
        "inference, not by the NLU stages.")


# --------------------------------------------------------------------------- #
def chapter5(r: Report):
    n_src, l_src = count_lines("src", (".ts", ".tsx"))
    n_py, l_py = count_lines("ml", (".py",))
    r.chapter(5, "System Design and Implementation")
    r.h2("5.1 Overall System Architecture")
    r.p("The application is layered so that each layer depends only on the ones below it (Figure 4). The "
        f"TypeScript code base contains {n_src} source files ({l_src:,} lines) under src/, and the Python "
        f"training and evaluation harness contains {n_py} files ({l_py:,} lines) under ml/.")
    r.figure(os.path.join(ASSETS, "fig_architecture.png"), 15.5, "Layered system architecture of VoiceRiders")
    r.table(
        ["Directory", "Responsibility"],
        [
            ["src/app", "Expo Router screens (home, Ride Mode, settings, onboarding)"],
            ["src/voice", "Microphone stream, energy VAD, PCM/WAV utilities, ASR providers (Whisper, cloud, mock)"],
            ["src/nlp", "Normalisation, intent classifier, entity extraction, fuzzy matcher, context, confidence, "
             "dispatcher, pure pipeline orchestration"],
            ["src/spotify", "PKCE authorisation, Web API client, playlists, search, playback, track selection"],
            ["src/adaptiveAudio", "Noise zones, moving average, hysteresis, cooldown, volume controller"],
            ["src/ride", "Ride Mode hook that owns the microphone and wires voice, NLP and adaptive audio"],
            ["src/state, src/services", "Observable stores; composition root that wires services once"],
            ["ml/", "Dataset, training, evaluation, WER harness, Python mirror of the NLP rules"],
            ["relay/", "Static HTTPS page that forwards the Spotify OAuth redirect to the app"],
        ],
        [3.8, 12.2], text="Source-code organisation", size=9.5,
    )
    r.h2("5.2 Software and Hardware Requirements")
    r.table(
        ["Category", "Requirement"],
        [
            ["Mobile OS", "Android 8.0+ (tested) or iOS 15+; microphone permission"],
            ["Phone hardware", "ARM64 CPU, ≥ 3 GB RAM recommended for Whisper base; ~200 MB free storage"],
            ["Account", "Spotify Premium (required by Spotify for playback control)"],
            ["Development machine", "Windows/macOS/Linux, Node.js, Python 3.10+, Expo CLI, EAS CLI"],
            ["Network", "Only for Spotify API calls and the one-time speech-model download"],
        ],
        [4.0, 12.0], text="Software and hardware requirements", size=10,
    )
    r.h2("5.3 Development Environment and Libraries")
    r.table(
        ["Library / tool", "Version", "Purpose"],
        [
            ["React Native", "0.86", "Cross-platform mobile UI runtime"],
            ["Expo SDK + Expo Router", "57", "Native modules, file-based navigation, CNG builds"],
            ["whisper.rn (whisper.cpp)", "0.7.x", "On-device Whisper inference"],
            ["expo-audio", "57", "Microphone streaming and audio session"],
            ["expo-auth-session, expo-crypto, expo-secure-store", "57", "PKCE OAuth and secure token storage"],
            ["TypeScript", "6.0", "Static typing of the whole app"],
            ["scikit-learn, NumPy", "1.9 / 2.x", "Training and evaluation of the intent model"],
            ["matplotlib", "3.11", "Report figures"],
            ["EAS Build", "–", "Cloud builds of the Android APK / AAB"],
        ],
        [6.0, 2.4, 7.6], text="Development environment and libraries", size=9.5,
    )
    r.h2("5.4 Audio Front-End Design and Configuration")
    r.p("The energy VAD (src/voice/vad/energyVad.ts) keeps an adaptive noise floor that tracks ambient "
        "level when no speech is active, and detects speech relative to it, so the same configuration works "
        "in a quiet room and on a highway:")
    r.code(excerpt("src/voice/vad/energyVad.ts", r"^\s*process\(frame", r"^  \}$", 48), size=8)
    r.h2("5.5 Text and Intent Encoding")
    r.p("Intents are a TypeScript string-union type shared by all layers. The classifier's vocabulary, "
        "IDF vector and coefficients are stored in model.json; the per-intent phrase lists and the "
        "normalisation lexicon are JSON files read by both TypeScript and Python. The on-device TF-IDF "
        "transform mirrors scikit-learn:")
    r.code(excerpt("src/nlp/intentClassifier/classifier.ts", r"^function extractFeatures", r"^}$", 40)
           + "\n\n" + excerpt("src/nlp/intentClassifier/classifier.ts", r"^function tfidfVector", r"^}$", 40),
           size=8)
    r.h2("5.6 Confidence Function Implementation")
    r.p("The confidence engine implements Equations (3)–(6) and records a human-readable reason for every "
        "adjustment, which is shown in the developer log and used in testing:")
    r.code(excerpt("src/nlp/confidence/confidenceEngine.ts", r"^export function computeConfidence", r"^}$", 70),
           size=7.8)
    r.h2("5.7 NLP Engine Implementation")
    r.body(
        "The pipeline (src/nlp/pipeline.ts) is pure and synchronous: given a transcript, an ASR confidence and "
        "the context, it returns the intent, entities, confidence, decision and reasons. The dispatcher "
        "(src/nlp/dispatcher/commandDispatcher.ts) is the only place where an intent becomes an action; it "
        "catches typed errors (for example SONG_OUT_OF_RANGE, SPOTIFY_NOT_CONNECTED) and turns them into a "
        "short spoken reply rather than a crash.",
        "**Song requests.** For PLAY_SONG, the entity extractor separates title and optional artist "
        "(“play believer by imagine dragons”). The Spotify layer searches the catalogue with several "
        "spelling variants and selects the result by fuzzy and phonetic title similarity, restricted to the "
        "named artist if one was given, preferring Spotify's popularity score among close candidates.",
        "**Whisper biasing.** The ASR provider passes an initial prompt listing the command words and a few "
        "song titles; Whisper conditions its decoding on this text, which makes it more likely to output "
        "“pause” than “paws” and to spell known titles correctly.",
        "**Adaptive Audio.** Every second, the controller takes a moving average of ambient dBFS from "
        "non-speech frames, maps it to one of five noise zones (QUIET to EXTREME), and applies a volume "
        "delta only after the zone has persisted for the dwell time and the cooldown has expired, so the "
        "volume does not oscillate.",
    )
    r.h2("5.8 Training Pipeline")
    r.code(excerpt("ml/train_intent_classifier.py", r"x_train, x_test, y_train, y_test = train_test_split",
                   r"classifier\.fit", 30), size=8)
    r.p("Commands: npm run ml:train (fit and export), npm run ml:eval-intent (compare approaches on the "
        "held-out split), npm run ml:wer (WER and command recovery per noise environment). The report "
        "experiments are produced by tools/report_experiments.py.")
    r.h2("5.9 Model Saving and Loading")
    r.body(
        "The trained model is saved as src/nlp/intentClassifier/model.json containing the class list, the "
        "vocabulary map, the IDF vector, the coefficient matrix, the intercepts and the training metrics. It "
        "is imported statically by classifier.ts, so it is bundled with the JavaScript and needs no native "
        "runtime. If the file is absent, the classifier falls back to the rule scorer alone.",
        "The Whisper model is not bundled; the app downloads it once on first launch from a configured URL "
        "into the app's document directory (expo-file-system), checks for updates at most every 12 hours, "
        "and loads it through a guarded dynamic import so that environments without the native module "
        "degrade gracefully.",
    )
    r.h2("5.10 Testing and Validation")
    r.bullets([
        "**Static checks:** TypeScript type-checking (tsc --noEmit) and ESLint (expo lint) on every change.",
        "**Train/serve parity:** the evaluation script loads the exported model.json and re-implements the "
        "TypeScript transform in Python, so the reported metrics describe the artefact that ships.",
        "**Held-out and repeated evaluation:** single committed split for regression tracking; "
        f"{N_RUNS} random splits for the report (Chapter 6).",
        "**Noise robustness:** paired reference/hypothesis transcripts per environment (WER harness).",
        "**Device testing:** Android development and preview builds via EAS, exercised in quiet rooms, "
        "with music playing, and outdoors; issues found there (wind and noise false triggers, a "
        "song-matching false positive) were fixed in the code base.",
    ])


# --------------------------------------------------------------------------- #
def chapter6(r: Report):
    r.chapter(6, "Experimental Setup and Evaluation")
    r.h2("6.1 Experimental Objectives")
    r.bullets([
        "E1: Measure intent classification quality of the rule, fuzzy, ML and hybrid approaches (objective O1).",
        "E2: Measure the consistency of those results across independent random splits.",
        "E3: Measure how accuracy depends on training-set size and on key hyper-parameters "
        "(C, n-gram features, fusion weight).",
        "E4: Measure the accept–reject (coverage–accuracy) trade-off of thresholding the intent score (O3).",
        "E5: Measure WER and command recovery under different noise environments (O2).",
    ], numbered=True)
    r.h2("6.2 Dataset / Environment Description")
    per = EXP["dataset"]["perIntent"]
    r.body(
        f"**Intent dataset** (ml/data/commands.jsonl): {N_UTT} utterances, each a JSON object with a text and "
        f"an intent label, across {len(per)} classes. For every intent the team wrote natural paraphrases, "
        "the exact phrasings in the project brief, and deliberately corrupted variants that imitate ASR "
        "errors in noise (“increse volum”, “paws the music”, “nex song”). The UNKNOWN class contains "
        "non-commands. Figure 5 shows the class distribution.",
        "**ASR robustness set** (ml/data/asr_samples.jsonl): 25 paired transcripts, five per environment "
        "(quiet, music playing, wind, engine, traffic), each with the reference text, an ASR-style "
        "hypothesis reflecting that environment's typical errors, and the intended intent.",
    )
    r.figure(os.path.join(ASSETS, "fig_dataset.png"), 14.5, "Number of utterances per intent in the dataset")
    r.h2("6.3 Experimental Configuration")
    r.table(
        ["Parameter", "Value / description"],
        [
            ["Learning algorithm", "TF-IDF (word 1–2-grams) + multinomial logistic regression; hybrid fusion with rules"],
            ["Regularisation (C)", "10 (swept 0.1–100)"],
            ["Class weighting", "balanced"],
            ["Optimiser", "L-BFGS, max 5,000 iterations"],
            ["Fusion weight w", "0.65 (swept 0–1)"],
            ["Decision threshold τ", "0.60 default (risk–coverage swept 0.20–0.95 on the intent score)"],
            ["Train / test split", "Stratified 70% / 30%"],
            ["Committed split", f"random_state = 42; {N_TEST} held-out utterances"],
            ["Independent runs", f"{N_RUNS} (random_state = 0 … {N_RUNS - 1})"],
            ["Batch size / replay buffer", "Not applicable (full-batch convex optimisation)"],
            ["Environment configuration", "Python 3.12, scikit-learn 1.9, NumPy; CPU only"],
        ],
        [4.8, 11.2], text="Experimental configuration", size=10,
    )
    r.h2("6.4 Training Parameters and Hyper-parameters")
    r.p("The full list of pipeline hyper-parameters is in Table 7 (Section 4.9). The swept values were: "
        "C ∈ {0.1, 0.3, 1, 3, 10, 30, 100}; features ∈ {word 1-gram, word 1–2-gram, word 1–3-gram, "
        "character 2–5-gram within word boundaries}; w ∈ {0, 0.1, …, 1.0} plus 0.65; training fraction "
        "∈ {0.2, 0.3, …, 1.0} of the 70% training split.")
    r.h2("6.5 Number of Training Runs and Independent Runs")
    r.p(f"Each configuration was trained and evaluated on {N_RUNS} independent stratified splits. Results "
        "are reported as mean ± sample standard deviation. Training is deterministic given the split, so "
        "the variation measures sensitivity to which utterances land in the test set, which is large for a "
        f"dataset of {N_UTT} utterances.")
    r.h2("6.6 Evaluation Metrics")
    r.table(
        ["Metric", "Definition", "Why it is used"],
        [
            ["Accuracy", "correct / total", "Overall rate of correct intents"],
            ["Precisionₖ, Recallₖ", "TP/(TP+FP), TP/(TP+FN) per intent", "Distinguish false triggers from misses"],
            ["Macro F1", "Mean of per-intent F1", "Treats small classes (STOP, UNKNOWN) fairly"],
            ["Confusion matrix", "True × predicted counts", "Shows which intents are confused"],
            ["Coverage", "Fraction of utterances with score ≥ τ", "How often the system acts"],
            ["Selective accuracy", "Accuracy on accepted utterances", "How safe the actions taken are"],
            ["WER", "(S + D + I) / N", "ASR quality per environment"],
            ["Command recovery", "Fraction of noisy hypotheses mapped to the right intent",
             "End-to-end robustness that matters to the rider"],
            ["Std. across runs", "Sample standard deviation", "Consistency / reliability of the estimate"],
        ],
        [3.4, 5.4, 7.2], text="Evaluation metrics", size=9.5,
    )
    r.h2("6.7 Baseline Methods for Comparison")
    r.bullets([
        "**Rule-based (exact):** keyword containment of multi-word phrases (score 0.95) with fuzzy fallback.",
        "**Fuzzy only:** maximum phrase similarity to each intent's phrase list, no containment shortcut.",
        "**ML only:** TF-IDF + logistic regression, argmax probability.",
        "**Hybrid (proposed, shipped):** 0.65 · ML + 0.35 · rules.",
    ])
    r.h2("6.8 Experimental Scenarios and Test Cases")
    r.table(
        ["Scenario", "Test cases"],
        [
            ["Clean commands", "Exact brief phrasings and paraphrases (“turn the music up”)"],
            ["ASR-corrupted commands", "Misspelt / homophone variants (“paws”, “increse volum”)"],
            ["Out-of-scope speech", "UNKNOWN utterances (chatter, fragments)"],
            ["Opposite-intent pairs", "increase vs decrease, next vs previous, play vs pause"],
            ["Noise environments", "Quiet, music playing, wind, engine, traffic (WER set)"],
            ["Small training data", "Learning curve from 20% to 100% of the training split"],
        ],
        [4.5, 11.5], text="Experimental scenarios", size=10,
    )
    r.h2("6.9 Evaluation Protocol")
    r.bullets([
        "Split the dataset with a stratified 70/30 split for the given seed.",
        "Fit the TF-IDF vectoriser and classifier on the training part only.",
        "Score all four approaches on the same held-out part; record accuracy, macro F1 and per-intent metrics.",
        f"Repeat for {N_RUNS} seeds; report mean and standard deviation.",
        "For sweeps, change one hyper-parameter at a time with all others at their shipped values.",
        "For WER, compute word-level edit distance per pair and recovery by running the NLP rules on each hypothesis.",
    ], numbered=True)


# --------------------------------------------------------------------------- #
def chapter7(r: Report):
    hy, rl, ml, fz = A["hybrid"], A["rule"], A["ml"], A["fuzzy"]
    c = COMMITTED
    curve = EXP["learningCurve"]
    fusion = EXP["fusionSweep"]
    feat = EXP["featureSweep"]
    csw = EXP["cSweep"]
    rc = EXP["riskCoverage"]
    best_w = max(fusion, key=lambda k: fusion[k]["mean"])
    char = feat["char_wb 2-5-gram"]
    shipped_feat = feat["word 1-2-gram (shipped)"]

    r.chapter(7, "Results and Discussion")
    r.h2("7.1 Training Performance Analysis")
    r.p(f"Table 15 reports the four approaches on the committed held-out split ({N_TEST} utterances, "
        "seed 42) and on the mean of the independent runs.")
    rows = []
    for key, name, ck in (("rule", "Rule-based", "exactRule"), ("fuzzy", "Fuzzy only", "fuzzyOnly"),
                          ("ml", "ML only (TF-IDF + LR)", "mlOnly"), ("hybrid", "**Hybrid (shipped)**",
                                                                     "hybridOnDevice")):
        rows.append([name, f3(c[ck]["accuracy"]), f3(c[ck]["macroF1"]),
                     f"{f3(A[key]['accuracy']['mean'])} ± {f3(A[key]['accuracy']['std'])}",
                     f"{f3(A[key]['macroF1']['mean'])} ± {f3(A[key]['macroF1']['std'])}"])
    r.table(["Approach", "Acc. (seed 42)", "Macro F1 (seed 42)", f"Acc. ({N_RUNS} runs)",
             f"Macro F1 ({N_RUNS} runs)"], rows, [4.6, 2.6, 2.8, 3.0, 3.0],
            text="Intent classification results", size=9.5)
    r.figure(os.path.join(ASSETS, "fig_approaches.png"), 14.5,
             f"Accuracy and macro F1 of each approach, mean ± std over {N_RUNS} runs")
    r.body(
        "**What is measured:** held-out accuracy and macro F1 of intent prediction. **Observed trend:** on the "
        "committed split all four approaches have the same accuracy (0.852), but the ML and hybrid models "
        f"have higher macro F1 ({f3(c['mlOnly']['macroF1'])} and {f3(c['hybridOnDevice']['macroF1'])} versus "
        f"{f3(c['exactRule']['macroF1'])}), mainly because the rule scorer never predicts the UNKNOWN class "
        "(F1 = 0), while the ML model recognises most out-of-scope utterances (F1 = 0.80) and the hybrid "
        "some of them (F1 = 0.33). Averaged over many splits, however, the rule scorer is the "
        f"most accurate ({f3(rl['accuracy']['mean'])}), the hybrid second ({f3(hy['accuracy']['mean'])}) and "
        f"ML alone last ({f3(ml['accuracy']['mean'])}). **Why:** the phrase lists were written to cover the "
        "brief's commands and are independent of the split, whereas the ML model sees only about 120 "
        "examples and cannot use tokens absent from its training part, which is exactly what corrupted "
        "test utterances contain. **What it indicates:** a single split can mislead; with this little data, "
        "curated vocabulary carries most of the accuracy and the ML model contributes mainly on out-of-scope "
        "and paraphrased inputs. The hybrid meets objective O1 (≥ 0.80 accuracy, ≥ 0.75 macro F1) on "
        "average, but the shipped fusion weight is not optimal (Section 7.9).",
    )
    r.h2("7.2 Per-Intent Analysis")
    r.figure(os.path.join(ASSETS, "fig_per_intent.png"), 14.5,
             "Per-intent F1 of the rule-based and hybrid approaches (committed split)")
    r.body(
        "**Measured:** F1 per intent on the committed split. **Trend:** the hybrid improves on the rule "
        "scorer for PLAY (0.75 → 1.00), PLAY_SONG (0.73 → 0.91), PREVIOUS_SONG (0.80 → 1.00), RESUME "
        "(0.80 → 0.89), STOP (0.86 → 1.00) and UNKNOWN (0 → 0.33), but it is worse on both volume "
        "intents (1.00 → 0.75 and 0.76). **Why:** the phrase rules catch the volume commands exactly, "
        "including their corrupted forms; the ML model, which on its own scores only 0.67 and 0.73 on them, "
        "confuses “increse” with “decrese” because both are unseen tokens next to the shared word "
        "“volume”, and with a weight of 0.65 it can override a correct rule decision. **Indication:** "
        "the two components have complementary strengths, and the fusion weight decides which one wins "
        "(Section 7.9). **Limitation:** each class has only 3–9 test examples, so a single error moves "
        "F1 by 0.1–0.2.",
    )
    r.h2("7.3 Learning Curve and Convergence Behaviour")
    pts = [curve[k] for k in sorted(curve, key=float)]
    r.figure(os.path.join(ASSETS, "fig_learning_curve.png"), 14.0,
             f"Learning curve: held-out accuracy versus training-set size (mean ± std, {N_RUNS} runs)")
    r.body(
        "**Measured:** accuracy as the number of training utterances grows from "
        f"{round(pts[0]['trainSize'])} to {round(pts[-1]['trainSize'])}. **Trend:** ML-only accuracy rises "
        f"steadily from {f3(pts[0]['ml']['mean'])} to {f3(pts[-1]['ml']['mean'])} and has not flattened; the "
        f"hybrid rises from {f3(pts[0]['hybrid']['mean'])} to {f3(pts[-1]['hybrid']['mean'])}. **Why:** the "
        "rule component gives the hybrid a high starting point that needs no data, while the statistical "
        "component keeps learning new vocabulary with every example. **Indication:** the model is "
        "data-limited, not capacity-limited; collecting more labelled utterances, especially real ASR "
        "outputs, is the most direct way to improve it. This also explains why the ML component does not yet "
        "beat the curated rules.",
    )
    r.h2("7.4 Confusion Analysis (Error Patterns)")
    r.figure(os.path.join(ASSETS, "fig_confusion.png"), 11.5,
             "Confusion matrix of the hybrid classifier on the committed held-out split")
    r.body(
        "**Measured:** counts of true versus predicted intents. **Trend:** all errors fall in two "
        "patterns: opposite volume commands (three DECREASE_VOLUME utterances predicted as INCREASE_VOLUME "
        "and one the other way) and out-of-scope speech absorbed into a real intent (four UNKNOWN utterances "
        "predicted as INCREASE_VOLUME, NEXT_SONG, PLAY_SONG and RESUME). Every other intent is classified "
        "without error. **Why:** corrupted forms of “increase” and “decrease” are one or two "
        "edits apart and share “volume”; UNKNOWN has no phrase list and few examples, so a stray "
        "command-like word pulls it toward a real intent. **Indication:** the first pattern is exactly the "
        "confusable pair for which the confidence engine applies the ambiguity penalty (Equation 5), turning "
        "some of these errors into rejections rather than wrong actions. The second pattern is the more "
        "serious one, because it represents potential false activations; at run time it is mitigated only "
        "if the fuzzy and context scores keep the final confidence below the threshold, which motivates "
        "more UNKNOWN training data.",
    )
    r.h2("7.5 Command Recovery under Noise (Task Completion)")
    envs = ["quiet", "music", "wind", "engine", "traffic"]
    r.table(["Environment", "Samples", "WER", "Command recovered"],
            [[e.capitalize(), WER[e]["samples"], f3(WER[e]["wer"]), pct(WER[e]["commandRecoveryRate"])]
             for e in envs] + [["**Overall**", WER["overall"]["samples"], f3(WER["overall"]["wer"]), "100.0%"]],
            [4.0, 3.0, 3.0, 4.0], text="Word error rate and command recovery per environment", size=10)
    r.figure(os.path.join(ASSETS, "fig_wer.png"), 14.0, "Word error rate versus command recovery per environment")
    r.body(
        "**Measured:** WER of noisy ASR hypotheses and the fraction from which the NLP layer recovers the "
        f"intended command. **Trend:** WER rises from 0 in quiet conditions to {f3(WER['wind']['wer'])} in "
        f"wind and {f3(WER['engine']['wer'])} with engine noise, yet every command is recovered. **Why:** "
        "the corrupted words are usually near-misses (edit distance 1–2) or homophones of command words, "
        "which normalisation, fuzzy matching and the phrase lists absorb. **Indication:** this supports the "
        "central design claim that WER is the wrong target for a command system; task completion can stay "
        "high even when two thirds of the words are wrong. **Limitation:** the 25 hypotheses were written by "
        "the team to imitate typical errors, not recorded from Whisper on a moving motorcycle; recovery on "
        "field recordings will be lower and is the most important next measurement.",
    )
    r.h2("7.6 Accept–Reject (Coverage–Accuracy) Analysis")
    r.figure(os.path.join(ASSETS, "fig_risk_coverage.png"), 14.0,
             "Selective accuracy and coverage versus threshold on the hybrid intent score")
    lo, mid, hi = rc["0.2"], rc["0.6"], rc["0.8"]
    r.body(
        "**Measured:** for every threshold on the hybrid intent score, the fraction of test utterances "
        f"accepted (coverage) and the accuracy among them, pooled over {N_RUNS} runs. **Trend:** at 0.20 the "
        f"system accepts {pct(lo['coverage'])} of utterances with {pct(lo['accuracyAccepted'])} accuracy; at "
        f"0.60, {pct(mid['coverage'])} with {pct(mid['accuracyAccepted'])}; at 0.80, {pct(hi['coverage'])} "
        f"with {pct(hi['accuracyAccepted'])}. **Why:** utterances with high fused scores are those where the "
        "ML model and the phrase rules agree, and agreement is strong evidence of correctness. "
        "**Indication:** the score is informative enough to support a refusal mechanism, meeting objective "
        "O3. **Limitation:** this analysis uses only the intent component of the confidence score; the ASR "
        "and context components require live audio and app state and are not available offline, so the "
        "deployed threshold of 0.60 on the full score is not directly comparable to the x-axis here.",
    )
    r.h2("7.7 Performance in Different Scenarios")
    r.body(
        "**Clean and paraphrased commands** are handled almost perfectly by all methods. **Corrupted "
        "commands** are where the rule/fuzzy component dominates: it recovers “increse volum” through "
        "edit distance even when those tokens are unseen in training. **Out-of-scope speech** is where the "
        "ML component is indispensable: only it learns to predict UNKNOWN. **Opposite-intent pairs** "
        "(increase/decrease volume) produce most of the remaining errors; the ambiguity penalty converts "
        "the close calls among them into rejections. **In the field**, two failure modes appeared during device testing and were fixed: "
        "wind gusts that passed the VAD produced short garbage transcripts that were spoken back to the "
        "rider (now rejected silently), and Soundex collisions caused a wrong song match (now guarded by the "
        "length-ratio rule in token similarity).",
    )
    r.h2("7.8 Comparative Evaluation of Approaches")
    r.body(
        f"Across {N_RUNS} runs, the hybrid is more accurate than ML alone by "
        f"{f3(hy['accuracy']['mean'] - ml['accuracy']['mean'])} and less accurate than the rule scorer by "
        f"{f3(rl['accuracy']['mean'] - hy['accuracy']['mean'])}. The rule and fuzzy-only scorers produce "
        "identical predictions on every split, meaning the keyword-containment shortcut never changes the "
        "top intent beyond what fuzzy similarity already gives. The hybrid's value over the rule scorer is "
        "qualitative rather than in accuracy: it can predict UNKNOWN and it produces graded probabilities "
        "that feed the confidence engine, whereas the rule scorer has no notion of out-of-scope input.",
    )
    r.h2("7.9 Hyper-parameter Sensitivity Analysis")
    r.figure(os.path.join(ASSETS, "fig_fusion.png"), 14.0,
             "Hybrid accuracy versus the ML weight w in the fusion (mean ± std)")
    r.body(
        "**Fusion weight.** Accuracy is highest at low ML weights: w = "
        f"{best_w} gives {f3(fusion[best_w]['mean'])}, compared with {f3(fusion['0.65']['mean'])} at the "
        f"shipped w = 0.65 and {f3(fusion['1.0']['mean'])} for ML alone (w = 1). A small ML share helps "
        f"(rules alone, w = 0, give {f3(fusion['0.0']['mean'])}) because it breaks ties and adds UNKNOWN "
        "detection without overriding the phrase lists. The shipped weight was chosen on the single "
        "committed split, where all settings tie on accuracy; this experiment shows w ≈ 0.1–0.2 would "
        "be a better default with the current data. As the dataset grows (Section 7.3), the optimal w is "
        "expected to rise.",
    )
    r.figure(os.path.join(ASSETS, "fig_c_sweep.png"), 14.0,
             "Accuracy versus regularisation strength C for ML-only and hybrid (mean ± std)")
    r.body(
        f"**Regularisation C.** ML-only accuracy improves slightly with weaker regularisation "
        f"({f3(csw['0.1']['ml']['mean'])} at C = 0.1 to {f3(csw['10']['ml']['mean'])} at C = 10) and is flat "
        f"beyond. The hybrid shows the opposite: {f3(csw['0.3']['hybrid']['mean'])} at C = 0.3 versus "
        f"{f3(csw['10']['hybrid']['mean'])} at C = 10. Strong regularisation flattens the ML probabilities, "
        "which has the same effect as a lower fusion weight: the rules decide more often. Both sweeps point "
        "the same way: with this little data, the hybrid should lean on the rules.",
    )
    r.table(["Feature set", "Accuracy (mean ± std)", "Macro F1 (mean ± std)"],
            [[k, f"{f3(v['accuracy']['mean'])} ± {f3(v['accuracy']['std'])}",
              f"{f3(v['macroF1']['mean'])} ± {f3(v['macroF1']['std'])}"] for k, v in feat.items()],
            [6.0, 5.0, 5.0], text=f"ML-only accuracy for different feature sets ({N_RUNS} runs)", size=10)
    r.body(
        f"**Features.** Character n-grams within word boundaries raise ML-only accuracy from "
        f"{f3(shipped_feat['accuracy']['mean'])} to {f3(char['accuracy']['mean'])} and macro F1 from "
        f"{f3(shipped_feat['macroF1']['mean'])} to {f3(char['macroF1']['mean'])}, because “increse” and "
        "“increase” share most of their character n-grams but no word token. This is the single largest "
        "improvement found and would let the ML model handle ASR corruption itself. It requires porting the "
        "character n-gram extractor to classifier.ts, which is listed as future work.",
    )
    r.h2("7.10 Performance Consistency Across Multiple Runs")
    r.figure(os.path.join(ASSETS, "fig_runs.png"), 14.5, "Held-out accuracy of each approach on each of the runs")
    r.body(
        f"**Measured:** accuracy on each of the {N_RUNS} splits. **Trend:** the rule scorer varies least "
        f"(std {f3(rl['accuracy']['std'])}, range {f3(rl['accuracy']['min'])}–{f3(rl['accuracy']['max'])}); "
        f"ML alone varies most (std {f3(ml['accuracy']['std'])}, range {f3(ml['accuracy']['min'])}–"
        f"{f3(ml['accuracy']['max'])}); the hybrid lies between (std {f3(hy['accuracy']['std'])}) and is the "
        "best method on some splits. **Why:** the rules do not depend on the split; the ML model's accuracy "
        "depends on whether corrupted variants of a command fall in training or test. **Indication:** "
        "differences smaller than about 0.04 between methods are within run-to-run noise, so conclusions "
        "should be drawn from multi-run means, not from a single split.",
    )
    r.h2("7.11 Interpretation of Experimental Results")
    r.bullets([
        "Robustness comes from the combination of stages. No single classifier is reliable on corrupted "
        "commands with this amount of data; normalisation, phrase rules and fuzzy matching carry the "
        "corrupted cases, and the ML model contributes out-of-scope detection and graded scores.",
        "WER is a poor proxy for a command system: 0.67 WER still yielded correct commands on the test pairs.",
        "The fused score is informative: raising the threshold monotonically increases the accuracy of "
        "accepted commands, which justifies the reject option.",
        "Two concrete, measured improvements are available: lowering the ML fusion weight to about 0.1–0.2 "
        "and switching to character n-gram features.",
    ])
    r.h2("7.12 Limitations and Challenges")
    r.bullets([
        f"Small dataset ({N_UTT} utterances, 3–9 test examples per class); per-intent metrics are noisy.",
        "The corrupted utterances and the WER hypotheses were written by the team, not recorded from Whisper "
        "on a moving motorcycle.",
        "End-to-end latency, battery use and false-activation rates were observed during device testing but "
        "not measured systematically.",
        "The confidence weights and threshold were set by design reasoning, not learned or calibrated.",
        "Spotify's Web API requires Premium and a network connection for every action; song search is limited "
        "by what the catalogue search returns for a misrecognised title.",
        "Challenges overcome: Spotify's rejection of custom-scheme OAuth redirects (solved with an HTTPS relay), "
        "running Whisper in a React Native app (guarded native import and runtime model download), and wind "
        "gusts triggering the VAD (silent rejection of low-confidence results).",
    ])


# --------------------------------------------------------------------------- #
def chapter8(r: Report):
    hy, rl = A["hybrid"], A["rule"]
    r.chapter(8, "Conclusion and Future Work")
    r.h2("8.1 Summary of the Project")
    r.body(
        "VoiceRiders is a mobile application that lets motorcycle riders control Spotify by voice in heavy "
        "noise. It combines on-device Whisper recognition, an adaptive energy VAD, text normalisation, a "
        "hybrid TF-IDF/logistic-regression and rule-based intent classifier, entity extraction, fuzzy and "
        "phonetic matching, context management and a confidence engine that executes a command only when "
        "the evidence is sufficient. A training and evaluation harness in Python mirrors the app's NLP "
        "logic so that reported metrics describe the shipped model.",
    )
    r.h2("8.2 Achievement of Project Objectives")
    r.table(
        ["Objective", "Target", "Result", "Status"],
        [
            ["O1 Intent accuracy", "≥ 0.80 acc., ≥ 0.75 macro F1",
             f"{f3(hy['accuracy']['mean'])} acc., {f3(hy['macroF1']['mean'])} macro F1 (hybrid, {N_RUNS} runs)",
             "Met"],
            ["O2 Noise robustness", "≥ 90% recovery at WER 0.4–0.7", "100% on 25 paired transcripts",
             "Met (on synthetic pairs)"],
            ["O3 Safe refusal", "Threshold trades coverage for accuracy",
             "Accuracy of accepted commands rises monotonically with threshold", "Met"],
            ["O4 On-device", "No audio leaves the phone", "VAD, Whisper and NLU run locally", "Met"],
            ["O5 Usable product", "Installable Android app", "EAS-built APK with Ride Mode, settings, onboarding",
             "Met"],
        ],
        [3.4, 3.8, 6.2, 2.6], text="Achievement of project objectives", size=9.5,
    )
    r.h2("8.3 Key Experimental Findings")
    r.bullets([
        f"Over {N_RUNS} splits the curated rule scorer was the most accurate single method "
        f"({f3(rl['accuracy']['mean'])}); the hybrid ({f3(hy['accuracy']['mean'])}) adds out-of-scope "
        "detection and graded scores.",
        "The ML model is data-limited: its learning curve was still rising at the full training set.",
        "Character n-grams and a lower ML fusion weight each raise accuracy to about 0.86.",
        "Commands were recovered from transcripts with up to 0.67 WER.",
        "Thresholding the fused score yields a clear coverage–accuracy trade-off.",
    ])
    r.h2("8.4 Contributions of the Proposed Approach")
    r.bullets([
        "An end-to-end, on-device SLU pipeline for a safety-critical, high-noise use case.",
        "A confidence engine with explicit safety rules (UNKNOWN cap, opposite-intent penalty, missing-title "
        "cap) that makes “do nothing” a first-class output.",
        "A train/serve-consistent design: shared JSON lexicons and a Python mirror that evaluates the exported "
        "model artefact itself.",
        "An honest, multi-run evaluation that identifies where the shipped configuration is sub-optimal.",
    ])
    r.h2("8.5 Limitations")
    r.p("The main limitations, discussed in Section 7.12, are the small and partly synthetic dataset, the "
        "absence of field-recorded WER, unmeasured latency and battery cost, hand-set confidence weights, "
        "and dependence on Spotify Premium and connectivity.")
    r.h2("8.6 Future Enhancements")
    r.bullets([
        "Record real Whisper transcripts on rides and grow the dataset to 200+ utterances per intent.",
        "Switch to character n-gram features (port the extractor to TypeScript) and re-tune the fusion weight.",
        "Learn the confidence weights and calibrate the threshold (for example by logistic calibration on "
        "logged decisions) instead of setting them by hand.",
        "Replace the energy VAD with a neural VAD (Silero / WebRTC) and evaluate false activations in wind.",
        "Measure end-to-end latency, CPU, memory and battery on several phones over 30-minute rides.",
        "Support Hindi and other Indian languages for commands, and Bluetooth helmet-intercom buttons as a fallback.",
    ])


# --------------------------------------------------------------------------- #
REFS = [
    'A. Radford, J. W. Kim, T. Xu, G. Brockman, C. McLeavey, and I. Sutskever, “Robust speech recognition '
    'via large-scale weak supervision,” in *Proc. 40th Int. Conf. Machine Learning (ICML)*, 2023, '
    'pp. 28492–28518.',
    'G. Gerganov, “whisper.cpp: Port of OpenAI’s Whisper model in C/C++,” GitHub repository, 2023. '
    '[Online]. Available: https://github.com/ggerganov/whisper.cpp',
    'J. Sohn, N. S. Kim, and W. Sung, “A statistical model-based voice activity detection,” *IEEE Signal '
    'Process. Lett.*, vol. 6, no. 1, pp. 1–3, Jan. 1999.',
    'J. Ramírez, J. C. Segura, C. Benítez, Á. de la Torre, and A. Rubio, “Efficient voice activity '
    'detection algorithms using long-term speech information,” *Speech Commun.*, vol. 42, no. 3–4, '
    'pp. 271–287, 2004.',
    'Silero Team, “Silero VAD: Pre-trained enterprise-grade voice activity detector,” GitHub repository, '
    '2021. [Online]. Available: https://github.com/snakers4/silero-vad',
    'S. F. Boll, “Suppression of acoustic noise in speech using spectral subtraction,” *IEEE Trans. '
    'Acoust., Speech, Signal Process.*, vol. 27, no. 2, pp. 113–120, Apr. 1979.',
    'A. Graves, A. Mohamed, and G. Hinton, “Speech recognition with deep recurrent neural networks,” in '
    '*Proc. IEEE ICASSP*, 2013, pp. 6645–6649.',
    'A. Hannun *et al.*, “Deep Speech: Scaling up end-to-end speech recognition,” arXiv:1412.5567, 2014.',
    'V. Panayotov, G. Chen, D. Povey, and S. Khudanpur, “Librispeech: An ASR corpus based on public domain '
    'audio books,” in *Proc. IEEE ICASSP*, 2015, pp. 5206–5210.',
    'J. Barker, R. Marxer, E. Vincent, and S. Watanabe, “The third ‘CHiME’ speech separation and '
    'recognition challenge: Dataset, task and baselines,” in *Proc. IEEE ASRU*, 2015, pp. 504–511.',
    'C. T. Hemphill, J. J. Godfrey, and G. R. Doddington, “The ATIS spoken language systems pilot corpus,” '
    'in *Proc. DARPA Speech and Natural Language Workshop*, 1990, pp. 96–101.',
    'B. Liu and I. Lane, “Attention-based recurrent neural network models for joint intent detection and '
    'slot filling,” in *Proc. Interspeech*, 2016, pp. 685–689.',
    'Q. Chen, Z. Zhuo, and W. Wang, “BERT for joint intent classification and slot filling,” '
    'arXiv:1902.10909, 2019.',
    'A. Coucke *et al.*, “Snips Voice Platform: An embedded spoken language understanding system for '
    'private-by-design voice interfaces,” arXiv:1805.10190, 2018.',
    'S. Larson *et al.*, “An evaluation dataset for intent classification and out-of-scope prediction,” in '
    '*Proc. EMNLP-IJCNLP*, 2019, pp. 1311–1316.',
    'G. Salton and C. Buckley, “Term-weighting approaches in automatic text retrieval,” *Inf. Process. '
    'Manage.*, vol. 24, no. 5, pp. 513–523, 1988.',
    'A. Joulin, E. Grave, P. Bojanowski, and T. Mikolov, “Bag of tricks for efficient text classification,” '
    'in *Proc. EACL*, 2017, pp. 427–431.',
    'Y. Kim, “Convolutional neural networks for sentence classification,” in *Proc. EMNLP*, 2014, '
    'pp. 1746–1751.',
    'V. I. Levenshtein, “Binary codes capable of correcting deletions, insertions, and reversals,” *Soviet '
    'Physics Doklady*, vol. 10, no. 8, pp. 707–710, 1966.',
    'W. E. Winkler, “String comparator metrics and enhanced decision rules in the Fellegi–Sunter model of '
    'record linkage,” in *Proc. Section on Survey Research Methods, American Statistical Association*, 1990, '
    'pp. 354–359.',
    'D. E. Knuth, *The Art of Computer Programming, Vol. 3: Sorting and Searching*. Reading, MA, USA: '
    'Addison-Wesley, 1973.',
    'R. Errattahi, A. El Hannani, and H. Ouahmane, “Automatic speech recognition errors detection and '
    'correction: A review,” *Procedia Comput. Sci.*, vol. 128, pp. 32–37, 2018.',
    'C. Guo, G. Pleiss, Y. Sun, and K. Q. Weinberger, “On calibration of modern neural networks,” in '
    '*Proc. ICML*, 2017, pp. 1321–1330.',
    'D. Hendrycks and K. Gimpel, “A baseline for detecting misclassified and out-of-distribution examples '
    'in neural networks,” in *Proc. ICLR*, 2017.',
    'D. L. Strayer and W. A. Johnston, “Driven to distraction: Dual-task studies of simulated driving and '
    'conversing on a cellular telephone,” *Psychol. Sci.*, vol. 12, no. 6, pp. 462–466, 2001.',
    'G. Tur and R. De Mori, *Spoken Language Understanding: Systems for Extracting Semantic Information from '
    'Speech*. Chichester, U.K.: Wiley, 2011.',
    'D. Jurafsky and J. H. Martin, *Speech and Language Processing*, 3rd ed. draft, 2024. [Online]. Available: '
    'https://web.stanford.edu/~jurafsky/slp3/',
    'C. D. Manning, P. Raghavan, and H. Schütze, *Introduction to Information Retrieval*. Cambridge, U.K.: '
    'Cambridge Univ. Press, 2008.',
    'F. Pedregosa *et al.*, “Scikit-learn: Machine learning in Python,” *J. Mach. Learn. Res.*, vol. 12, '
    'pp. 2825–2830, 2011.',
    'N. Sakimura, J. Bradley, and N. Agarwal, “Proof Key for Code Exchange by OAuth Public Clients,” IETF '
    'RFC 7636, Sep. 2015.',
    'D. Hardt, “The OAuth 2.0 Authorization Framework,” IETF RFC 6749, Oct. 2012.',
    'Spotify AB, “Web API reference,” Spotify for Developers. [Online]. Available: '
    'https://developer.spotify.com/documentation/web-api',
    'Expo, “Expo SDK documentation (SDK 57),” [Online]. Available: https://docs.expo.dev',
    'J. Li, L. Deng, Y. Gong, and R. Haeb-Umbach, “An overview of noise-robust automatic speech '
    'recognition,” *IEEE/ACM Trans. Audio, Speech, Lang. Process.*, vol. 22, no. 4, pp. 745–777, 2014.',
    'mybigday, “whisper.rn: React Native binding of whisper.cpp,” GitHub repository. [Online]. Available: '
    'https://github.com/mybigday/whisper.rn',
]


def references(r: Report):
    r.unnumbered_heading("REFERENCES")
    for i, ref in enumerate(REFS, start=1):
        para = r.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        para.paragraph_format.left_indent = Cm(1.0)
        para.paragraph_format.first_line_indent = Cm(-1.0)
        para.paragraph_format.space_after = Pt(4)
        para.paragraph_format.line_spacing = 1.15
        set_font(para.add_run(f"[{i}]\t"), size=11)
        Report._rich(para, ref, size=11)


def appendices(r: Report):
    # A
    r.unnumbered_heading("APPENDIX A – SOURCE CODE")
    r.p("The complete source code (TypeScript app, Python harness, configuration and documentation) is "
        "submitted separately as the project repository. This appendix lists the files that implement the "
        "NLP pipeline and reproduces the key excerpts not already shown in Chapter 5.")
    files = [
        "src/nlp/pipeline.ts", "src/nlp/preprocessing/normalize.ts", "src/nlp/preprocessing/numberWords.ts",
        "src/nlp/intentClassifier/classifier.ts", "src/nlp/entityExtractor/songRequest.ts",
        "src/nlp/entityExtractor/volumeTarget.ts", "src/nlp/fuzzyMatcher/index.ts",
        "src/nlp/fuzzyMatcher/levenshtein.ts", "src/nlp/fuzzyMatcher/jaroWinkler.ts",
        "src/nlp/fuzzyMatcher/phonetic.ts", "src/nlp/context/contextManager.ts",
        "src/nlp/confidence/confidenceEngine.ts", "src/nlp/dispatcher/commandDispatcher.ts",
        "src/voice/vad/energyVad.ts", "src/voice/asr/whisper/onDeviceWhisperProvider.ts",
        "src/adaptiveAudio/adaptiveAudioController.ts", "src/spotify/playback/trackSelection.ts",
        "ml/train_intent_classifier.py", "ml/evaluate_intent_classifier.py", "ml/evaluate_asr_wer.py",
        "ml/nlp_reference.py", "tools/report_experiments.py",
    ]
    rows = []
    for f in files:
        path = os.path.join(ROOT, f)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                rows.append([f, sum(1 for _ in fh)])
    r.table(["File", "Lines"], rows, [13.0, 3.0], text="Source files of the NLP pipeline and harness", size=9.5)
    r.h3("A.1 Fuzzy token similarity (src/nlp/fuzzyMatcher/index.ts)")
    r.code(excerpt("src/nlp/fuzzyMatcher/index.ts", r"^export function tokenSimilarity", r"^}$", 40), size=8)
    r.h3("A.2 Levenshtein distance (src/nlp/fuzzyMatcher/levenshtein.ts)")
    r.code(read_src("src/nlp/fuzzyMatcher/levenshtein.ts"), size=7.8)
    r.h3("A.3 Rule scorer and hybrid fusion (src/nlp/intentClassifier/classifier.ts)")
    r.code(excerpt("src/nlp/intentClassifier/classifier.ts", r"^function ruleScores", r"^}$", 30) + "\n\n"
           + excerpt("src/nlp/intentClassifier/classifier.ts", r"^export function classifyIntent", r"^}$", 60),
           size=7.8)
    r.h3("A.4 Word error rate (ml/evaluate_asr_wer.py)")
    r.code(excerpt("ml/evaluate_asr_wer.py", r"^def ", r"^def main", 40), size=7.8)

    # B
    r.unnumbered_heading("APPENDIX B – ENVIRONMENT CONFIGURATION AND PARAMETERS")
    r.table(
        ["Parameter", "Value"],
        [["startThresholdDb / endThresholdDb", "8 dB / 4 dB above noise floor"],
         ["minSpeechMs / minSilenceMs / maxUtteranceMs", "150 / 500 / 4,500 ms"],
         ["noiseFloorAdaptation", "0.05 per frame"],
         ["initial / min / max noise floor", "−50 / −70 / −25 dBFS"],
         ["Pre-roll buffer", "300 ms"]],
        [8.0, 8.0], text="Voice activity detector configuration", size=10)
    r.table(
        ["Setting", "Gentle", "Balanced", "Strong"],
        [["Zone delta (NOISY / VERY_NOISY / EXTREME)", "+1 / +1 / +2", "+1 / +2 / +2", "+2 / +3 / +3"],
         ["Smoothing window", "5.0 s", "4.0 s", "2.5 s"],
         ["Cooldown", "12 s", "10 s", "6 s"],
         ["Hysteresis dwell / margin", "6.0 s / 4 dB", "6.0 s / 4 dB", "3.5 s / 2 dB"],
         ["Maximum volume", "85%", "90%", "100%"]],
        [6.4, 3.2, 3.2, 3.2], text="Adaptive Audio profiles (zone boundaries −45 / −38 / −32 / −26 dBFS)",
        size=9.5)
    r.table(
        ["Variable / setting", "Value"],
        [["EXPO_PUBLIC_WHISPER_MODEL_URL", "huggingface.co/ggerganov/whisper.cpp …/ggml-base.en.bin"],
         ["Alternative models", "ggml-tiny.en.bin (~75 MB), ggml-small.en.bin (~466 MB)"],
         ["Whisper threads", "4 (EXPO_PUBLIC_WHISPER_MAX_THREADS)"],
         ["Model update check", "every 12 hours at most"],
         ["Spotify scopes", "playback state/modify, playlists read, user read"],
         ["OAuth", "Authorization Code + PKCE (S256), HTTPS redirect relay"]],
        [6.0, 10.0], text="Application configuration", size=9.5)
    r.code("pip install -r ml/requirements.txt\n"
           "npm run ml:train          # fit + export src/nlp/intentClassifier/model.json\n"
           "npm run ml:eval-intent    # held-out comparison of rule / fuzzy / ML / hybrid\n"
           "npm run ml:wer            # WER + command recovery per environment\n"
           "python tools/report_experiments.py   # multi-run experiments + figures for this report\n"
           "python tools/make_project_report.py  # this report (DOCX + PDF)", size=8.5)

    # C
    r.unnumbered_heading("APPENDIX C – ADDITIONAL EXPERIMENTAL RESULTS")
    hyb = COMMITTED["hybridOnDevice"]["perIntent"]
    r.table(["Intent", "Precision", "Recall", "F1", "Support"],
            [[k, f3(v["precision"]), f3(v["recall"]), f3(v["f1-score"]), int(v["support"])] for k, v in hyb.items()],
            [5.0, 2.6, 2.6, 2.6, 2.6], text="Per-intent metrics of the hybrid classifier (committed split)",
            size=10)
    curve = EXP["learningCurve"]
    r.table(["Training fraction", "Training utterances", "ML only", "Hybrid"],
            [[k, round(v["trainSize"]), f"{f3(v['ml']['mean'])} ± {f3(v['ml']['std'])}",
              f"{f3(v['hybrid']['mean'])} ± {f3(v['hybrid']['std'])}"]
             for k, v in sorted(curve.items(), key=lambda kv: float(kv[0]))],
            [3.5, 3.5, 4.5, 4.5], text="Learning-curve values (accuracy, mean ± std)", size=10)
    fusion = EXP["fusionSweep"]
    r.table(["ML weight w", "Hybrid accuracy (mean ± std)"],
            [[k, f"{f3(v['mean'])} ± {f3(v['std'])}"] for k, v in sorted(fusion.items(), key=lambda kv: float(kv[0]))],
            [5.0, 7.0], text="Fusion-weight sweep", size=10)
    rc = EXP["riskCoverage"]
    r.table(["Threshold", "Coverage", "Accuracy of accepted"],
            [[k, pct(v["coverage"]), pct(v["accuracyAccepted"]) if v["accuracyAccepted"] is not None else "–"]
             for k, v in sorted(rc.items(), key=lambda kv: float(kv[0]))],
            [4.0, 4.0, 5.0], text="Risk–coverage values (hybrid intent score)", size=10)

    # D
    r.unnumbered_heading("APPENDIX D – SAMPLE EXECUTION OUTPUTS AND SCREENSHOTS")
    r.p("The screenshots below were captured on an Android phone (model I2221) running the release build "
        "(v1.0.5) with on-device Whisper base.en. They are unedited device screenshots.", size=11)
    shots = [(f, c) for f, c in SCREENSHOTS if os.path.exists(os.path.join(SCREENSHOTS_DIR, f))]
    per_row = 3
    rows = (len(shots) + per_row - 1) // per_row
    t = r.doc.add_table(rows=rows, cols=per_row)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    no_borders(t)
    for idx, (fn, cap) in enumerate(shots):
        cell = t.rows[idx // per_row].cells[idx % per_row]
        cell.width = Cm(5.3)
        para = cell.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.line_spacing = 1.0
        para.add_run().add_picture(os.path.join(SCREENSHOTS_DIR, fn), height=Cm(9.2))
        cp = cell.add_paragraph(style="Caption")
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(cp.add_run("Figure "), size=9.5, bold=True)
        field_run(cp, "SEQ Figure \\* ARABIC", size=9.5, bold=True)
        set_font(cp.add_run(f": {cap}"), size=9.5, bold=True)
    for row in t.rows:
        trpr = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        cant.set(qn("w:val"), "true")
        trpr.append(cant)
    r.p("Device log for consecutive utterances in Ride Mode, captured with adb logcat on 23 November 2026 "
        "(timestamps and process prefix trimmed). Two commands execute; a click picked up by the microphone "
        "is transcribed as “(click)”, scores 0.50 and is rejected:", size=11, before=6)
    r.code(
        "01:18:40.129 [voice:asr:on-device] \"increase volume.\" (1494 ms, 25600 samples)\n"
        "01:18:40.158 [voice:controller] \"increase volume.\" -> INCREASE_VOLUME (0.89, execute)\n"
        "             intent=INCREASE_VOLUME (hybrid, p=0.87) | fuzzy=1.00 asr=0.75 context=1.00\n"
        "             final=0.89 -> execute\n"
        "01:18:47.496 [voice:asr:on-device] \"decrease volume.\" (1560 ms, 27200 samples)\n"
        "01:18:47.520 [voice:controller] \"decrease volume.\" -> DECREASE_VOLUME (0.90, execute)\n"
        "             intent=DECREASE_VOLUME (hybrid, p=0.89) | fuzzy=1.00 asr=0.75 context=1.00\n"
        "             final=0.90 -> execute\n"
        "01:18:54.358 [voice:asr:on-device] \"(click)\" (1526 ms, 17600 samples)\n"
        "01:18:54.369 [voice:controller] \"(click)\" -> RESUME (0.50, reject)\n"
        "             playback is already running | intent=RESUME (hybrid, p=0.29)\n"
        "             fuzzy=0.59 asr=0.75 context=0.75 | final=0.50 -> reject", size=7.8)
    r.p("The log also gives a measured ASR latency: about 1.5 s per utterance for Whisper base.en on this "
        "phone, for utterances of 1.1–2.8 s of audio.", size=11)

    # E
    r.unnumbered_heading("APPENDIX E – INDIVIDUAL CONTRIBUTIONS OF TEAM MEMBERS")
    joint = ("All four members worked together on every part of the project: problem framing and "
             "literature survey, dataset creation and labelling, NLP pipeline and model training, the voice "
             "front-end (VAD and on-device Whisper), Spotify integration, Adaptive Audio, UI/UX, device "
             "testing, experiments, documentation and presentation.")
    t = r.doc.add_table(rows=1 + len(MEMBERS), cols=3)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_borders(t)
    for j, h in enumerate(("Register Number", "Student Name", "Contribution")):
        cell = t.rows[0].cells[j]
        cell.text = ""
        shade(cell, "D9E2F3")
        set_font(cell.paragraphs[0].add_run(h), size=11, bold=True)
    for i, (reg, n) in enumerate(MEMBERS, start=1):
        for j, v in enumerate((reg, n)):
            cell = t.rows[i].cells[j]
            cell.text = ""
            set_font(cell.paragraphs[0].add_run(v), size=11)
    merged = t.cell(1, 2).merge(t.cell(len(MEMBERS), 2))
    merged.text = ""
    merged.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    set_font(merged.paragraphs[0].add_run(joint), size=11)
    for row in t.rows:
        row.cells[0].width, row.cells[1].width, row.cells[2].width = Cm(3.8), Cm(4.2), Cm(8.0)


# =========================================================================== #
def build():
    make_diagrams()
    r = Report()
    cover(r)
    r.new_section("lowerRoman", start=1, header=None)
    front_matter(r)
    r.new_section("decimal", start=1, header=f"{SHORT_TITLE} – Project Report")
    chapter1(r)
    chapter2(r)
    chapter3(r)
    chapter4(r)
    chapter5(r)
    chapter6(r)
    chapter7(r)
    chapter8(r)
    references(r)
    appendices(r)
    # the first section (cover) has no footer
    s0 = r.doc.sections[0]
    s0.footer.paragraphs[0].text = ""

    r.save(DOCX)
    print("saved", DOCX)

    import win32com.client  # type: ignore

    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        document = word.Documents.Open(DOCX)
        document.Fields.Update()
        for i in range(1, document.TablesOfContents.Count + 1):
            document.TablesOfContents(i).Update()
        for i in range(1, document.TablesOfFigures.Count + 1):
            document.TablesOfFigures(i).Update()
        document.Fields.Update()
        document.SaveAs2(DOCX, FileFormat=16)
        document.ExportAsFixedFormat(PDF, 17)
        document.Close(False)
    finally:
        word.Quit()
    print("saved", PDF)


if __name__ == "__main__":
    build()
