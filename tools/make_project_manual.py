"""Build the bilingual (English + Hindi) VoiceRiders project manual.

Outputs:
  docs/manual/VoiceRiders-Project-Manual-EN-HI.docx
  docs/manual/VoiceRiders-Project-Manual-EN-HI.pdf   (via Word COM)

The template structure follows NLP_Project_User_Manual_Template.pdf:
title page, about/contents, getting started, illustrated guide, features and a
worked example, NLP implementation, workflow diagram, troubleshooting.
"""

from __future__ import annotations

import os
from datetime import date

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "docs", "manual", "assets")
OUT_DIR = os.path.join(HERE, "..", "docs", "manual")
os.makedirs(OUT_DIR, exist_ok=True)

DOCX = os.path.join(OUT_DIR, "VoiceRiders-Project-Manual-EN-HI.docx")
PDF = os.path.join(OUT_DIR, "VoiceRiders-Project-Manual-EN-HI.pdf")

DARK = RGBColor(0x11, 0x18, 0x27)
MUTED = RGBColor(0x4B, 0x55, 0x63)
GREEN = RGBColor(0x15, 0x80, 0x3D)
ACCENT = RGBColor(0x0E, 0x6D, 0xA8)
HINDI_FONT = "Nirmala UI"
ENGLISH_FONT = "Calibri"

TEAM_NAME = "Neural Nomads"
TEAM_NUMBER = "Team 2"

JOINT_EN = (
    "All four members worked together on every part: problem framing, NLP pipeline and model "
    "training, Android voice module, Spotify integration, UI/UX, testing and documentation."
)
JOINT_HI = (
    "चारों सदस्यों ने हर भाग पर मिलकर काम किया — समस्या की पहचान, NLP प्रक्रिया और मॉडल "
    "प्रशिक्षण, Android वॉइस मॉड्यूल, Spotify एकीकरण, UI/UX, परीक्षण और दस्तावेज़ीकरण।"
)


# --------------------------------------------------------------------------- #
# low-level helpers
# --------------------------------------------------------------------------- #
def shade(cell, hex_fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tc_pr.append(shd)


def set_cell_margins(table, top=60, bottom=60, left=90, right=90) -> None:
    tbl_pr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        node = OxmlElement(f"w:{tag}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        mar.append(node)
    tbl_pr.append(mar)


def table_borders(table, color="BFC9D9", size=4) -> None:
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), str(size))
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)
        borders.append(element)
    tbl_pr.append(borders)


def set_run_font(run, name: str, size: float | None = None, bold: bool | None = None,
                 color: RGBColor | None = None, italic: bool | None = None) -> None:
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
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)
    rfonts.set(qn("w:cs"), name)
    rfonts.set(qn("w:eastAsia"), name)


def para(doc, text="", size=10.5, bold=False, italic=False, color=None,
         space_after=4, align=None, hindi=False, style=None):
    p = doc.add_paragraph(style=style or ("Hindi" if hindi else None))
    if text:
        run = p.add_run(text)
        set_run_font(run, HINDI_FONT if hindi else ENGLISH_FONT, size, bold, color, italic)
    p.paragraph_format.space_after = Pt(space_after)
    if align is not None:
        p.alignment = align
    return p


def bullets(doc, items, size=10.5, hindi=False):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        run = p.add_run(item)
        set_run_font(run, HINDI_FONT if hindi else ENGLISH_FONT, size)
        p.paragraph_format.space_after = Pt(2)


def heading(doc, text, level=1, page_break=True, hindi=False):
    h = doc.add_heading(level=level)
    run = h.add_run(text)
    set_run_font(run, HINDI_FONT if hindi else ENGLISH_FONT,
                 16 if level == 1 else 12.5,
                 bold=True,
                 color=GREEN if level == 1 else DARK)
    h.paragraph_format.space_before = Pt(0 if page_break else 10)
    h.paragraph_format.space_after = Pt(6)
    if page_break:
        h.paragraph_format.page_break_before = True
    return h


def subheading(doc, text, hindi=False):
    h = doc.add_heading(level=2)
    run = h.add_run(text)
    set_run_font(run, HINDI_FONT if hindi else ENGLISH_FONT, 12, bold=True, color=DARK)
    h.paragraph_format.space_before = Pt(8)
    h.paragraph_format.space_after = Pt(3)
    return h


def caption(doc, text, hindi=False):
    p = doc.add_paragraph()
    run = p.add_run(text)
    set_run_font(run, HINDI_FONT if hindi else ENGLISH_FONT, 8.5, italic=True, color=MUTED)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(8)
    return p


def figure(doc, filename, width_cm, cap, hindi=False):
    path = os.path.join(ASSETS, filename)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(path, width=Cm(width_cm))
    caption(doc, cap, hindi=hindi)


def make_table(doc, headers, rows, widths_cm, hindi=False, font_size=9.2, header_fill="E8F5EC"):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table_borders(table)
    set_cell_margins(table)

    for i, text in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.width = Cm(widths_cm[i])
        shade(cell, header_fill)
        cell.text = ""
        run = cell.paragraphs[0].add_run(text)
        set_run_font(run, HINDI_FONT if hindi else ENGLISH_FONT, font_size, bold=True, color=DARK)
        cell.paragraphs[0].paragraph_format.space_after = Pt(0)

    for row in rows:
        cells = table.add_row().cells
        for i, text in enumerate(row):
            cells[i].width = Cm(widths_cm[i])
            cells[i].text = ""
            run = cells[i].paragraphs[0].add_run(str(text))
            set_run_font(run, HINDI_FONT if hindi else ENGLISH_FONT, font_size)
            cells[i].paragraphs[0].paragraph_format.space_after = Pt(0)

    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def add_field(paragraph, instr: str, size=9, color=MUTED) -> None:
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr_el = OxmlElement("w:instrText")
    instr_el.set(qn("xml:space"), "preserve")
    instr_el.text = instr
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr_el)
    run._r.append(fld_sep)
    run._r.append(text)
    run._r.append(fld_end)
    set_run_font(run, ENGLISH_FONT, size, color=color)


def add_toc(doc) -> None:
    p = doc.add_paragraph()
    run = p.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-2" \\h \\z \\u'
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = "The contents will be generated when the field is updated."
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(sep)
    run._r.append(txt)
    run._r.append(end)


# --------------------------------------------------------------------------- #
# document setup
# --------------------------------------------------------------------------- #
def setup_document() -> Document:
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.9)
    section.bottom_margin = Cm(1.8)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)
    section.header_distance = Cm(1.0)
    section.footer_distance = Cm(0.9)
    section.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    normal.font.name = ENGLISH_FONT
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.line_spacing = 1.08
    rpr = normal.element.get_or_add_rPr()
    rfonts = OxmlElement("w:rFonts")
    rfonts.set(qn("w:ascii"), ENGLISH_FONT)
    rfonts.set(qn("w:hAnsi"), ENGLISH_FONT)
    rfonts.set(qn("w:cs"), ENGLISH_FONT)
    rfonts.set(qn("w:eastAsia"), ENGLISH_FONT)
    rpr.append(rfonts)

    hindi = doc.styles.add_style("Hindi", 1)
    hindi.base_style = doc.styles["Normal"]
    hindi.font.name = HINDI_FONT
    hindi.font.size = Pt(11)
    hindi.paragraph_format.space_after = Pt(4)
    hindi.paragraph_format.line_spacing = 1.18
    hrpr = hindi.element.get_or_add_rPr()
    hrfonts = OxmlElement("w:rFonts")
    hrfonts.set(qn("w:ascii"), HINDI_FONT)
    hrfonts.set(qn("w:hAnsi"), HINDI_FONT)
    hrfonts.set(qn("w:cs"), HINDI_FONT)
    hrfonts.set(qn("w:eastAsia"), HINDI_FONT)
    hrpr.append(hrfonts)

    # Header (not on the title page)
    header = section.header
    hp = header.paragraphs[0]
    hp.text = ""
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(17.0), alignment=2)  # right
    r1 = hp.add_run("VoiceRiders  ·  User Manual")
    set_run_font(r1, ENGLISH_FONT, 8.5, color=MUTED)
    r2 = hp.add_run(f"\t{TEAM_NAME}  ·  Version 1.0")
    set_run_font(r2, ENGLISH_FONT, 8.5, color=MUTED)
    # border under the header
    ppr = hp._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bot = OxmlElement("w:bottom")
    bot.set(qn("w:val"), "single")
    bot.set(qn("w:sz"), "4")
    bot.set(qn("w:space"), "2")
    bot.set(qn("w:color"), "D5DCE6")
    pbdr.append(bot)
    ppr.append(pbdr)

    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("Page ")
    set_run_font(r, ENGLISH_FONT, 8.5, color=MUTED)
    add_field(fp, "PAGE")
    r = fp.add_run(" of ")
    set_run_font(r, ENGLISH_FONT, 8.5, color=MUTED)
    add_field(fp, "NUMPAGES")

    return doc


# --------------------------------------------------------------------------- #
# title pages
# --------------------------------------------------------------------------- #
def title_page_en(doc: Document) -> None:
    p = para(doc, "NATURAL LANGUAGE PROCESSING COURSE PROJECT", size=10, bold=True,
             color=ACCENT, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=14)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    icon = os.path.join(HERE, "..", "assets", "icon.png")
    if os.path.exists(icon):
        p.add_run().add_picture(icon, width=Cm(1.7))
    p.paragraph_format.space_after = Pt(4)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("VoiceRiders")
    set_run_font(r, ENGLISH_FONT, 30, bold=True, color=DARK)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("User Manual and NLP Implementation Guide")
    set_run_font(r, ENGLISH_FONT, 14, bold=True, color=GREEN)
    p.paragraph_format.space_after = Pt(6)

    para(doc,
         "VoiceRiders lets motorcycle riders control their own Spotify account by voice. Spoken commands "
         "are understood on the phone and performed through the Spotify Web API, so both hands stay on the bars.",
         size=10, align=WD_ALIGN_PARAGRAPH.CENTER, color=MUTED, space_after=6)

    figure(doc, "fig_setup.png", 6.0,
           "Figure 1. VoiceRiders setup screen: Spotify account and speech model, the two one-time steps.")

    make_table(doc,
               ["Team name", "Team number"],
               [[TEAM_NAME, TEAM_NUMBER]],
               [9.0, 8.0], font_size=8.6)

    team = make_table(doc,
               ["Team member", "Roll number / ID", "Project contribution"],
               [
                   ["[Name 1]", "[Roll number]", "Voice front-end: VAD, on-device Whisper ASR, Ride Mode"],
                   ["[Name 2]", "[Roll number]", "NLP: normalization, intent classifier, entities, confidence"],
                   ["[Name 3]", "[Roll number]", "Spotify OAuth/PKCE, search, playback, device volume"],
                   ["[Name 4]", "[Roll number]", "UI/UX, onboarding, testing, documentation and presentation"],
               ],
               [4.2, 3.6, 9.2], font_size=8.4)
    team.cell(0, 2).text = ""
    run = team.cell(0, 2).paragraphs[0].add_run("Joint contribution")
    set_run_font(run, ENGLISH_FONT, 8.4, bold=True)
    merged = team.cell(1, 2).merge(team.cell(4, 2))
    merged.text = ""
    run = merged.paragraphs[0].add_run(JOINT_EN)
    set_run_font(run, ENGLISH_FONT, 8.4)

    make_table(doc,
               ["Course and section", "Department / institution"],
               [["[Course code] Natural Language Processing — Section [X]",
                 "Department of Computer Science and Engineering, Amrita Vishwa Vidyapeetham"]],
               [7.6, 9.4], font_size=8.4)

    make_table(doc,
               ["Faculty guide", "Manual version and date"],
               [["[Faculty name]", "Version 1.0 — December 2026"]],
               [7.6, 9.4], font_size=8.4)


def title_page_hi(doc: Document) -> None:
    doc.add_page_break()

    p = para(doc, "प्राकृतिक भाषा प्रसंस्करण पाठ्यक्रम परियोजना", size=10, bold=True,
             color=ACCENT, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=14, hindi=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    icon = os.path.join(HERE, "..", "assets", "icon.png")
    if os.path.exists(icon):
        p.add_run().add_picture(icon, width=Cm(1.7))
    p.paragraph_format.space_after = Pt(4)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("VoiceRiders")
    set_run_font(r, ENGLISH_FONT, 30, bold=True, color=DARK)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("उपयोगकर्ता पुस्तिका और NLP कार्यान्वयन मार्गदर्शिका")
    set_run_font(r, HINDI_FONT, 14, bold=True, color=GREEN)
    p.paragraph_format.space_after = Pt(6)

    para(doc,
         "VoiceRiders मोटरसाइकिल सवारों को अपने स्पॉटिफ़ाई खाते को आवाज़ से नियंत्रित करने में मदद करता है। "
         "बोले गए आदेश फ़ोन पर समझे जाते हैं और Spotify Web API से लागू होते हैं, जिससे दोनों हाथ हैंडल पर रहते हैं।",
         size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, color=MUTED, space_after=6, hindi=True)

    figure(doc, "fig_setup.png", 6.0,
           "चित्र 1. VoiceRiders सेटअप स्क्रीन — स्पॉटिफ़ाई खाता और स्पीच मॉडल, दोनों एक बार के चरण।", hindi=True)

    make_table(doc,
               ["टीम का नाम", "टीम संख्या"],
               [[TEAM_NAME, TEAM_NUMBER]],
               [9.0, 8.0], hindi=True, font_size=8.6)

    team = make_table(doc,
               ["टीम सदस्य", "रोल नंबर / आईडी", "परियोजना में योगदान"],
               [
                   ["[नाम 1]", "[रोल नंबर]", "वॉइस फ्रंट-एंड: VAD, डिवाइस पर Whisper ASR, Ride Mode"],
                   ["[नाम 2]", "[रोल नंबर]", "NLP: सामान्यीकरण, इरादा वर्गीकरण, इकाइयाँ, विश्वास स्तर"],
                   ["[नाम 3]", "[रोल नंबर]", "Spotify OAuth/PKCE, खोज, प्लेबैक, डिवाइस वॉल्यूम"],
                   ["[नाम 4]", "[रोल नंबर]", "UI/UX, ऑनबोर्डिंग, परीक्षण, दस्तावेज़ और प्रस्तुति"],
               ],
               [4.2, 3.6, 9.2], hindi=True, font_size=8.4)
    team.cell(0, 2).text = ""
    run = team.cell(0, 2).paragraphs[0].add_run("संयुक्त योगदान")
    set_run_font(run, HINDI_FONT, 8.4, bold=True)
    merged = team.cell(1, 2).merge(team.cell(4, 2))
    merged.text = ""
    run = merged.paragraphs[0].add_run(JOINT_HI)
    set_run_font(run, HINDI_FONT, 8.4)

    make_table(doc,
               ["पाठ्यक्रम और वर्ग", "विभाग / संस्थान"],
               [["[कोर्स कोड] प्राकृतिक भाषा प्रसंस्करण — वर्ग [X]",
                 "कंप्यूटर साइंस एंड इंजीनियरिंग विभाग, अमृता विश्व विद्यापीठम"]],
               [7.6, 9.4], hindi=True, font_size=8.4)

    make_table(doc,
               ["संकाय मार्गदर्शक", "पुस्तिका संस्करण और दिनांक"],
               [["[संकाय का नाम]", "संस्करण 1.0 — दिसंबर 2026"]],
               [7.6, 9.4], hindi=True, font_size=8.4)


# --------------------------------------------------------------------------- #
# English sections
# --------------------------------------------------------------------------- #
def en_sections(doc: Document) -> None:
    # 1. About
    heading(doc, "About the app and contents")
    para(doc, "What the app does", size=11, bold=True)
    para(doc,
         "Motorcycle riders cannot safely unlock a phone, open Spotify and tap a song at speed. "
         "VoiceRiders takes short spoken commands such as “play believer”, “next song” or "
         "“set volume to 70”, understands them with an on-device NLP pipeline, and performs the "
         "action through the rider's own Spotify account. It returns a short spoken confirmation "
         "and a live status screen, so the rider keeps both hands on the bars.")

    para(doc, "When to use it", size=11, bold=True)
    make_table(doc,
               ["User goal", "Feature to use", "What the user receives"],
               [
                   ["Start a particular song without stopping",
                    "Play a song by name", "The track starts inside the playlist/album context; the reply names it"],
                   ["Skip or pause at a signal", "Next / previous / pause / resume", "Playback changes and a short confirmation is spoken"],
                   ["Adjust loudness with gloves on", "Volume up/down or an absolute level", "The phone's media stream moves one hardware step or to the requested level"],
                   ["Ride with the phone in a pocket", "Ride Mode with background listening", "The microphone keeps listening with the screen locked"],
               ],
               [4.8, 4.4, 7.6])

    para(doc, "Contents", size=11, bold=True)
    add_toc(doc)

    para(doc, "Who should read which sections", size=11, bold=True)
    make_table(doc,
               ["Reader", "Recommended path"],
               [
                   ["First-time users", "Read Getting started, then follow the illustrated walkthrough in How to use the app."],
                   ["Faculty and reviewers", "Use the worked example and the NLP implementation chapter to check how each method contributes to a result."],
                   ["Team and developers", "The technical guide and troubleshooting sections list the components, limits and recovery steps."],
               ],
               [4.4, 12.4])

    # 2. Getting started
    heading(doc, "Getting started")
    para(doc, "What you need", size=11, bold=True)
    make_table(doc,
               ["Requirement", "Details for this app"],
               [
                   ["Platform and access", "Android 7 or newer (verified on Android 13–16); a physical phone. iPhone is not supported yet."],
                   ["Permissions or account", "Microphone, notifications for background listening, and permission to install apps from an unknown source. Spotify Premium is required; Spotify blocks playback control for Free accounts."],
                   ["Supported input", "English voice commands, one short utterance at a time (up to 12 words). Speech is recognised on the phone; no audio is uploaded."],
                   ["Storage and network", "About 140 MB for the speech model (one-time download). Internet is needed for Spotify playback and search."],
                   ["Spotify development mode", "While the Spotify app is in Development Mode, each tester's Spotify account email must be added in the developer dashboard (current limit: 5 users). Extended Quota Mode removes that list."],
               ],
               [4.0, 13.0], font_size=8.8)

    para(doc, "Open the app for the first time", size=11, bold=True)
    bullets(doc, [
        "Install the APK from the project's GitHub Releases page and allow “install from unknown sources” when Android asks.",
        "Open the app, tap Connect Spotify, and approve access on the Spotify page.",
        "Download the speech model when the first-run card appears (about 140 MB). Keep the app open until it finishes.",
        "Optional: choose a playlist from Home. Songs can also be played by name without one.",
        "Tap Start Ride Mode. If Android offers a battery-optimisation exemption, allow it so listening continues with the screen off.",
    ])
    figure(doc, "fig_home.png", 5.4,
           "Figure 2. Home screen with Spotify connected, the speech model ready and Ride Mode available.")

    para(doc, "Find your way around", size=11, bold=True)
    make_table(doc,
               ["Control or screen", "Where it is and what it opens"],
               [
                   ["Home", "Selected playlist (optional), speech-model status, Adaptive Audio toggle and Start Ride Mode."],
                   ["Ride Mode", "The live screen: status, Last command (Heard / Intent / Confidence / Decision / Response), Microphone diagnostics, Volume diagnostics."],
                   ["Settings", "Microphone choice, speech engine, confidence threshold, volume test buttons, app updates and privacy notes."],
               ],
               [4.2, 12.8], font_size=8.8)

    # 3. How to use
    heading(doc, "How to use the app")
    para(doc, "This walkthrough plays one real song end to end: “One Name” from the film Jailer.")

    para(doc, "1. Enter the input", size=11, bold=True)
    para(doc,
         "Open Ride Mode and say the command in one breath: “play One Name from Jailer”. "
         "There is no field to fill — the microphone is already listening, and the frame counter on the "
         "Microphone card should keep climbing.")
    figure(doc, "fig_ride_listen.png", 4.8,
           "Figure 3a. Ride Mode listening. The spoken command is captured as one utterance.")

    para(doc, "2. Run the feature", size=11, bold=True)
    para(doc,
         "The app closes the utterance, transcribes it with Whisper, and classifies it. The Last command card "
         "shows the exact transcript, the intent and the confidence; the decision must be execute. "
         "“from Jailer” is treated as an album hint, not part of the title.")
    figure(doc, "fig_intent.png", 7.0,
           "Figure 3b. Last command: Heard “play one name from jailer”, intent PLAY_SONG, confidence 0.87, decision execute.")

    para(doc, "3. Read the result", size=11, bold=True)
    para(doc,
         "The spoken reply says “Playing One Name by Anirudh Ravichander”, the Now playing row shows the track, "
         "and the queue stays available so “next song” works afterwards. There is nothing to clear: say another "
         "song, or pause when you stop.")
    figure(doc, "fig_ride_result.png", 4.5,
           "Figure 3c. The result for the input in Figure 3a: the track is playing and the volume step is recorded.")

    # 4. Features
    heading(doc, "Features and a worked example")
    para(doc, "Feature details", size=11, bold=True)
    make_table(doc,
               ["Feature", "When to use it", "How to open it", "Output to expect"],
               [
                   ["Play a song by name", "A specific song is wanted", "Ride Mode → say “play <title>” (optionally “by <artist>” or “from <film>”)", "The track starts; the reply names it"],
                   ["Next / previous", "Skip or replay", "“next song”, “previous song”, “change song”", "The track changes; the reply confirms"],
                   ["Pause / resume", "Stopping at a signal", "“pause”, “resume”, “stop”", "Playback state changes"],
                   ["Volume", "Road noise changes", "“increase volume”, “decrease volume”, “set volume to 70”", "One hardware step, or the requested level; the Volume card records it"],
                   ["Screen-off listening", "Phone in a pocket", "Start Ride Mode, allow background running", "Microphone stays active with the screen locked"],
                   ["Optional playlist", "Prefer saved songs", "Home → Choose a playlist", "Playlist-first matching for regional spellings"],
               ],
               [3.5, 3.7, 5.6, 4.2], font_size=8.8)

    para(doc, "Worked example for “Play a song by name”", size=11, bold=True)
    make_table(doc,
               ["Record from the demonstration", "Observed run"],
               [
                   ["Purpose", "Show that a spoken title plus a film name starts the correct track without touching the phone."],
                   ["Input", "“play One Name from Jailer”"],
                   ["Settings", "Spotify Premium · Bluetooth headset · on-device Whisper base.en · confidence threshold 0.60"],
                   ["Output", "Heard: “play one name from jailer” · Intent: PLAY_SONG (0.87) · Reply: “Playing One Name by Anirudh Ravichander.”"],
                   ["Interpretation", "The title “one name” is matched against Spotify titles, while “jailer” only widens the search. The top result is played inside its album context, so the queue survives."],
               ],
               [4.6, 12.4])

    para(doc, "A case that needs review", size=11, bold=True)
    make_table(doc,
               ["Input variation", "What happened and what to check"],
               [
                   ["“play believer” in strong wind, without earphones",
                    "The VAD may open on a gust and Whisper may return a stray word. Rejections are deliberately silent, so the app may simply do nothing. Check Last command → Heard: if the transcript is wrong, repeat with the artist (“play believer by imagine dragons”) or use earphones so the microphone hears the rider, not the road."],
                   ["A film title only (“play the song from Jailer”)",
                    "There is no title to match, so the app stays silent instead of guessing. Say the song name."],
               ],
               [5.0, 12.0])

    # 5. NLP implementation
    heading(doc, "How NLP is implemented")
    para(doc,
         "VoiceRiders turns one short spoken utterance into one Spotify action. The language work is a hybrid "
         "classifier (TF-IDF + logistic regression, combined with deterministic rules and fuzzy matching), "
         "followed by entity extraction and a confidence gate that decides whether to act or stay silent.")

    para(doc, "Map course concepts to the app", size=11, bold=True)
    make_table(doc,
               ["App feature", "NLP concept", "Actual method or component", "Visible effect"],
               [
                   ["Voice command capture", "Speech recognition", "Energy VAD + Whisper base.en via whisper.rn, on the phone", "The Heard row shows the transcript"],
                   ["Intent understanding", "Text classification", "TF-IDF + logistic regression (65%) fused with rules and fuzzy matching (35%)", "The Intent row shows PLAY_SONG, NEXT_SONG, etc."],
                   ["Song title / artist / film", "Entity extraction", "Cleaned tokens, patterns for “by” and “from”, number words kept", "The title and hint passed to Spotify search"],
                   ["Song matching", "String similarity and ranking", "Soundex, Jaro-Winkler, Levenshtein, transliteration key, Spotify popularity", "The correct track starts; no random songs"],
                   ["Act or stay silent", "Confidence scoring", "ASR + intent + fuzzy + context, threshold 0.60, noise filter", "The Decision row shows execute or a silent reject"],
                   ["Wind and road noise", "Signal preprocessing", "Energy VAD, noise floor, known noise transcripts", "No spoken prompt for a gust"],
               ],
               [3.4, 3.4, 6.4, 3.8], font_size=8.6)

    para(doc, "Explain one feature in detail: play a song by name", size=11, bold=True)
    make_table(doc,
               ["Stage", "What happens"],
               [
                   ["Input preparation",
                    "Lowercase, punctuation removed, spoken numbers collapsed for the classifier, but song titles use the words before that collapse (“one name” stays “one name”, not “1 name”). Synonyms such as “track” and “song” are canonicalised; the title keeps stop-words (“shape of you”)."],
                   ["Processing",
                    "The classifier returns PLAY_SONG. Entities extract title = “one name” and film = “jailer”. Spotify is searched with the title and the film as a hint; candidates are ranked by title similarity and popularity, so “One Name” wins over unrelated tracks."],
                   ["Output in the interface",
                    "The dispatcher starts the track inside the selected playlist or its album, speaks “Playing One Name by Anirudh Ravichander”, and updates the Now playing and Last command cards."],
               ],
               [4.0, 13.0])

    para(doc, "What the team built", size=11, bold=True)
    make_table(doc,
               ["Component", "Contribution"],
               [
                   ["Team implementation", "The full on-device pipeline, the Android voice module (AudioRecord input pinning, device volume, foreground service), the Ride Mode UI, the Spotify integration and the evaluation harness."],
                   ["Reused components", "Whisper (base.en) through whisper.rn; Spotify Web API for search and playback; scikit-learn for the offline TF-IDF + logistic-regression model, exported to model.json; Expo/React Native for the app."],
                   ["Training data", "177 short command utterances (123 train / 54 held out), with an 0.852 held-out accuracy for the intent classifier."],
               ],
               [4.0, 13.0])

    # 6. Workflow
    heading(doc, "NLP workflow diagram")
    para(doc,
         "One user action becomes one visible result. The arrows show what passes between components; the only "
         "network call is to the Spotify Web API.")
    figure(doc, "fig_workflow.png", 17.0,
           "Figure 4. The VoiceRiders pipeline processing one spoken command and returning a Spotify action and a spoken confirmation.")

    para(doc, "Trace one input through the diagram", size=11, bold=True)
    make_table(doc,
               ["Point in the flow", "This run"],
               [
                   ["Input", "“play One Name from Jailer” captured by the microphone as one utterance."],
                   ["Intermediate stages",
                    "VAD → 16 kHz WAV → Whisper text “play one name from jailer” → normalization → TF-IDF/LogReg + rules → PLAY_SONG 0.87 → title “one name”, film “jailer” → confidence 0.87, execute → Spotify search with the film hint → candidates ranked → “One Name” by Anirudh Ravichander."],
                   ["Final output", "Playback starts inside the album context; the app speaks and shows “Playing One Name by Anirudh Ravichander”; the Last command card records the decision."],
               ],
               [4.2, 12.8])

    # 7. Troubleshooting
    heading(doc, "Troubleshooting and reference")
    para(doc, "Troubleshooting", size=11, bold=True)
    make_table(doc,
               ["What the user sees", "What to check", "What to do next"],
               [
                   ["“Couldn't find <title>.”", "The Spotify search found nothing similar; the Heard row may show a misspelling.", "Say the title and artist (“play X by Y”), or say the film with “from”. Confirm the correct spelling in Heard."],
                   ["The app stays silent after a gust", "The utterance was rejected as noise; this is deliberate.", "No action needed. For a real command, repeat it closer to the microphone; wear earphones."],
                   ["“Connect Spotify first.”", "The OAuth session expired or the account is on Free.", "Reconnect from Home; verify Premium is active."],
                   ["“App not allowed” on the Spotify page", "The tester's email is not on the Development Mode allowlist.", "Add the email in the Spotify developer dashboard, or use an approved account."],
                   ["Volume does not change", "The output route may be Bluetooth with its own volume, or the phone is at its limit.", "Tap Test: one step louder/quieter and read the trace; try the phone's physical keys; enable “Call audio” for a headset mic."],
                   ["No speech model", "The one-time download did not finish.", "Open the speech-model card and download again; keep the app open."],
                   ["The headset microphone is not used", "Bluetooth mics appear only on the call route.", "Enable “Call audio” for the headset, then tap Re-detect microphone in Ride Mode."],
               ],
               [4.6, 5.8, 6.6], font_size=8.8)

    para(doc, "Limits and responsible use", size=11, bold=True)
    make_table(doc,
               ["Known limitation", "What the user should check"],
               [
                   ["Wind, a nearby conversation or music from the phone speaker can produce a wrong or rejected transcript.",
                    "Use earphones or helmet comms; check Last command → Heard; repeat with the artist name. The app never guesses from a weak match."],
                   ["Spotify Development Mode limits the app to 5 authorised accounts; Extended Quota Mode removes the list.",
                    "Each tester must be added with the email on their Spotify account and must have Premium. Rotate batches until Extended Quota is approved."],
                   ["Android only. Some manufacturer skins (vivo/OriginOS, MIUI, Samsung) treat background audio and Bluetooth mics differently.",
                    "Allow background running, enable Call audio for the headset, and use the Re-detect microphone button."],
                   ["Speech recognition is on-device and offline; the model is about 140 MB.",
                    "Download it once on Wi-Fi. A newer model is offered automatically when the published file changes."],
               ],
               [8.2, 8.8], font_size=8.8)

    para(doc, "Handling user input", size=11, bold=True)
    para(doc,
         "Commands are transcribed on the phone by Whisper; audio is not uploaded anywhere. Spotify OAuth tokens are "
         "stored only in Android's encrypted storage, and there is no VoiceRiders server. Network requests go to "
         "Spotify (playback and search), the OAuth relay used for the redirect, and the model host when the model is "
         "downloaded. Do not speak sensitive information: any utterance may be transcribed and stored in the "
         "Last command card for the current session.")

    para(doc, "Glossary and references", size=11, bold=True)
    make_table(doc,
               ["Term", "Plain-language meaning"],
               [
                   ["VAD", "Voice activity detection: decides when a burst of sound is one utterance."],
                   ["ASR", "Automatic speech recognition: turns audio into text (Whisper here)."],
                   ["Intent", "What the rider wants to do, e.g. PLAY_SONG or NEXT_SONG."],
                   ["Entity", "A useful fragment inside the sentence, e.g. the song title or artist."],
                   ["TF-IDF", "A numeric representation that weights words by how informative they are."],
                   ["Logistic regression", "A classifier that turns those numbers into intent probabilities."],
                   ["Confidence", "How sure the pipeline is; below 0.60 it stays silent."],
                   ["Transliteration key", "A spelling-normalised key for romanised Indian titles (Kesaria → Kesariya)."],
                   ["Soundex", "A phonetic code; used carefully so unrelated long words do not match."],
               ],
               [4.4, 12.6], font_size=8.8)

    para(doc, "References: Spotify Web API (developer.spotify.com/documentation/web-api); whisper.cpp and whisper.rn "
              "(github.com/ggerganov/whisper.cpp, github.com/mybigday/whisper.rn); Expo SDK documentation "
              "(docs.expo.dev); scikit-learn user guide (scikit-learn.org); Jaro-Winkler and Soundex descriptions in "
              "the project's src/nlp/fuzzyMatcher.", size=9, color=MUTED)

    para(doc, "Support and version history", size=11, bold=True)
    make_table(doc,
               ["Support", "Version history"],
               [
                   ["[Team contact email] — include the feature, a non-sensitive example command and the observed result.",
                    "1.0 · December 2026 · First bilingual edition: setup, walkthrough, NLP chapter, workflow diagram and troubleshooting."],
               ],
               [8.4, 8.6], font_size=8.8)


# --------------------------------------------------------------------------- #
# Hindi sections
# --------------------------------------------------------------------------- #
def hi_sections(doc: Document) -> None:
    heading(doc, "ऐप के बारे में और विषय-सूची", hindi=True)
    para(doc, "ऐप क्या करता है", size=11, bold=True, hindi=True)
    para(doc,
         "मोटरसाइकिल चलाते समय फ़ोन खोलकर स्पॉटिफ़ाई में गाना चुनना सुरक्षित नहीं है। VoiceRiders छोटे बोले गए आदेश — "
         "जैसे “play believer”, “next song” या “set volume to 70” — सुनता है, उन्हें फ़ोन पर चलने वाली NLP प्रक्रिया से "
         "समझता है, और सवार के अपने स्पॉटिफ़ाई खाते में कार्रवाई करता है। जवाब में छोटी आवाज़-पुष्टि और लाइव स्थिति "
         "स्क्रीन मिलती है, जिससे दोनों हाथ हैंडल पर रहते हैं।", hindi=True)

    para(doc, "कब उपयोग करें", size=11, bold=True, hindi=True)
    make_table(doc,
               ["उपयोगकर्ता का लक्ष्य", "कौन-सी सुविधा", "उपयोगकर्ता को क्या मिलता है"],
               [
                   ["रुके बिना कोई गाना चलाना", "नाम से गाना चलाना", "गाना प्लेलिस्ट/एल्बम के संदर्भ में शुरू होता है; जवाब में नाम बोला जाता है"],
                   ["सिग्नल पर रोकना या बदलना", "अगला / पिछला / रोकें / जारी रखें", "प्लेबैक बदलता है और छोटी पुष्टि बोली जाती है"],
                   ["दस्ताने पहनकर आवाज़ बदलना", "आवाज़ बढ़ाएँ/घटाएँ या स्तर सेट करें", "फ़ोन की मीडिया आवाज़ एक हार्डवेयर कदम या माँगे गए स्तर तक जाती है"],
                   ["फ़ोन जेब में रखकर चलाना", "Ride Mode और बैकग्राउंड सुनना", "स्क्रीन बंद होने पर भी माइक्रोफ़ोन सुनता रहता है"],
               ],
               [4.8, 4.4, 7.6], hindi=True)

    para(doc, "विषय-सूची", size=11, bold=True, hindi=True)
    for line in [
        "1. ऐप के बारे में और विषय-सूची",
        "2. शुरुआत कैसे करें",
        "3. ऐप का उपयोग कैसे करें",
        "4. विशेषताएँ और एक उदाहरण",
        "5. NLP कैसे लागू किया गया है",
        "6. NLP कार्यप्रवाह आरेख",
        "7. समस्या-समाधान और संदर्भ",
    ]:
        para(doc, line, size=10.5, hindi=True, space_after=1)

    para(doc, "कौन कौन-से भाग पढ़ें", size=11, bold=True, hindi=True)
    make_table(doc,
               ["पाठक", "सुझाया गया क्रम"],
               [
                   ["पहली बार उपयोग करने वाले", "शुरुआत कैसे करें पढ़ें, फिर ऐप का उपयोग कैसे करें वाले भाग में चित्रों वाला मार्गदर्शन देखें।"],
                   ["संकाय और समीक्षक", "उदाहरण और NLP कार्यान्वयन अध्याय देखें — हर विधि का परिणाम कैसे बनता है।"],
                   ["टीम और डेवलपर", "तकनीकी मार्गदर्शिका और समस्या-समाधान में घटक, सीमाएँ और उपाय हैं।"],
               ],
               [4.4, 12.4], hindi=True)

    # 2
    heading(doc, "शुरुआत कैसे करें", hindi=True)
    para(doc, "क्या चाहिए", size=11, bold=True, hindi=True)
    make_table(doc,
               ["आवश्यकता", "इस ऐप के लिए विवरण"],
               [
                   ["प्लेटफ़ॉर्म और पहुँच", "Android 7 या नया (Android 13–16 पर जाँचा गया); असली फ़ोन। iPhone अभी समर्थित नहीं है।"],
                   ["अनुमतियाँ और खाता", "माइक्रोफ़ोन, बैकग्राउंड सुनने के लिए सूचनाएँ, और अज्ञात स्रोत से ऐप इंस्टॉल करने की अनुमति। Spotify Premium आवश्यक है; Free खातों पर Spotify प्लेबैक नियंत्रण रोकता है।"],
                   ["समर्थित इनपुट", "अंग्रेज़ी में बोले गए छोटे आदेश, एक बार में एक वाक्य (12 शब्द तक)। पहचान फ़ोन पर होती है; ऑडियो कहीं नहीं भेजा जाता।"],
                   ["संग्रहण और नेटवर्क", "स्पीच मॉडल के लिए लगभग 140 MB (एक बार)। Spotify खोज और प्लेबैक के लिए इंटरनेट चाहिए।"],
                   ["Spotify डेवलपमेंट मोड", "जब तक Spotify ऐप Development Mode में है, हर परीक्षक का Spotify ईमेल डेवलपर डैशबोर्ड में जोड़ना होता है (वर्तमान सीमा: 5 उपयोगकर्ता)। Extended Quota Mode मंज़ूरी के बाद यह सूची हट जाती है।"],
               ],
               [4.0, 13.0], hindi=True, font_size=8.8)

    para(doc, "पहली बार ऐप खोलें", size=11, bold=True, hindi=True)
    bullets(doc, [
        "GitHub Releases पृष्ठ से APK इंस्टॉल करें; Android पूछे तो “अज्ञात स्रोत से इंस्टॉल” की अनुमति दें।",
        "ऐप खोलें, Connect Spotify पर टैप करें और Spotify पृष्ठ पर अनुमति दें।",
        "पहली स्क्रीन पर दिखने वाले कार्ड से स्पीच मॉडल डाउनलोड करें (लगभग 140 MB)। पूरा होने तक ऐप खुला रखें।",
        "चाहें तो Home से प्लेलिस्ट चुनें। प्लेलिस्ट के बिना भी गाना नाम से चलाया जा सकता है।",
        "Start Ride Mode पर टैप करें। Android बैटरी-ऑप्टिमाइज़ेशन छूट दे तो अनुमति दें, ताकि स्क्रीन बंद होने पर भी सुनना जारी रहे।",
    ], hindi=True)
    figure(doc, "fig_home.png", 7.0,
           "चित्र 2. Home स्क्रीन — Spotify जुड़ा है, स्पीच मॉडल तैयार है और Ride Mode उपलब्ध है।", hindi=True)

    para(doc, "स्क्रीन और नियंत्रण", size=11, bold=True, hindi=True)
    make_table(doc,
               ["नियंत्रण / स्क्रीन", "कहाँ है और क्या खोलता है"],
               [
                   ["स्वागत / सेटअप", "पहली स्क्रीन: Spotify जोड़ें और स्पीच मॉडल डाउनलोड करें, स्थिति के साथ।"],
                   ["Home", "चुनी हुई प्लेलिस्ट (वैकल्पिक), स्पीच मॉडल की स्थिति, Adaptive Audio और Start Ride Mode।"],
                   ["Ride Mode", "लाइव स्क्रीन: स्थिति, Last command (Heard / Intent / Confidence / Decision / Response), माइक्रोफ़ोन और वॉल्यूम डायग्नोस्टिक्स।"],
                   ["Settings", "माइक्रोफ़ोन चयन, स्पीच इंजन, विश्वास सीमा, वॉल्यूम परीक्षण बटन, ऐप अपडेट और गोपनीयता।"],
               ],
               [4.2, 12.8], hindi=True)

    # 3
    heading(doc, "ऐप का उपयोग कैसे करें", hindi=True)
    para(doc, "यह उदाहरण एक असली गाना शुरू से अंत तक चलाता है: फ़िल्म Jailer का “One Name”।", hindi=True)

    para(doc, "1. इनपुट दें", size=11, bold=True, hindi=True)
    para(doc,
         "Ride Mode खोलें और एक साँस में आदेश बोलें: “play One Name from Jailer”। कोई फ़ील्ड भरनी नहीं होती — "
         "माइक्रोफ़ोन पहले से सुन रहा है, और Microphone कार्ड का frame counter बढ़ता रहना चाहिए।", hindi=True)
    figure(doc, "fig_ride_listen.png", 7.0,
           "चित्र 3a. Ride Mode सुन रहा है। बोला गया आदेश एक utterance के रूप में पकड़ा जाता है।", hindi=True)

    para(doc, "2. सुविधा चलाएँ", size=11, bold=True, hindi=True)
    para(doc,
         "ऐप utterance बंद करता है, Whisper से टेक्स्ट बनाता है और इरादा पहचानता है। Last command कार्ड में सही "
         "transcript, intent और confidence दिखते हैं; decision execute होना चाहिए। “from Jailer” को एल्बम संकेत "
         "माना जाता है, गाने के नाम का हिस्सा नहीं।", hindi=True)
    figure(doc, "fig_intent.png", 9.2,
           "चित्र 3b. Last command: Heard “play one name from jailer”, intent PLAY_SONG, confidence 0.87, decision execute।", hindi=True)

    para(doc, "3. परिणाम पढ़ें", size=11, bold=True, hindi=True)
    para(doc,
         "आवाज़ में जवाब आता है “Playing One Name by Anirudh Ravichander”, Now playing पंक्ति में गाना दिखता है, "
         "और कतार बनी रहती है ताकि बाद में “next song” काम करे। कुछ साफ़ करने की ज़रूरत नहीं: दूसरा गाना बोलें "
         "या रुकने पर pause कहें।", hindi=True)
    figure(doc, "fig_ride_result.png", 7.0,
           "चित्र 3c. चित्र 3a के इनपुट का परिणाम: गाना चल रहा है और वॉल्यूम का कदम दर्ज है।", hindi=True)

    # 4
    heading(doc, "विशेषताएँ और एक उदाहरण", hindi=True)
    para(doc, "सुविधाओं का विवरण", size=11, bold=True, hindi=True)
    make_table(doc,
               ["सुविधा", "कब उपयोग करें", "कैसे खोलें", "क्या अपेक्षित है"],
               [
                   ["नाम से गाना", "कोई खास गाना चाहिए", "Ride Mode → “play <नाम>” (चाहें तो “by <कलाकार>” या “from <फ़िल्म>”)", "गाना शुरू होता है; जवाब में नाम आता है"],
                   ["अगला / पिछला", "गाना बदलना या दोहराना", "“next song”, “previous song”, “change song”", "गाना बदलता है; पुष्टि बोली जाती है"],
                   ["रोकें / जारी रखें", "सिग्नल पर रुकना", "“pause”, “resume”, “stop”", "प्लेबैक स्थिति बदलती है"],
                   ["आवाज़", "सड़क का शोर बदले", "“increase volume”, “decrease volume”, “set volume to 70”", "एक हार्डवेयर कदम या माँगा गया स्तर; Volume कार्ड में दर्ज"],
                   ["स्क्रीन बंद सुनना", "फ़ोन जेब में", "Ride Mode शुरू करें, बैकग्राउंड की अनुमति दें", "स्क्रीन बंद होने पर भी माइक्रोफ़ोन सक्रिय"],
                   ["वैकल्पिक प्लेलिस्ट", "सहेजे गाने पसंद", "Home → Choose a playlist", "क्षेत्रीय वर्तनी के लिए प्लेलिस्ट-पहले मिलान"],
               ],
               [3.5, 3.7, 5.6, 4.2], hindi=True, font_size=8.6)

    para(doc, "“नाम से गाना” का उदाहरण", size=11, bold=True, hindi=True)
    make_table(doc,
               ["प्रदर्शन का रिकॉर्ड", "देखा गया परिणाम"],
               [
                   ["उद्देश्य", "दिखाना कि बोला गया नाम और फ़िल्म का नाम मिलकर सही गाना बिना फ़ोन छुए चलाते हैं।"],
                   ["इनपुट", "“play One Name from Jailer”"],
                   ["सेटिंग्स", "Spotify Premium · Bluetooth हेडसेट · डिवाइस पर Whisper base.en · confidence सीमा 0.60"],
                   ["आउटपुट", "Heard: “play one name from jailer” · Intent: PLAY_SONG (0.87) · जवाब: “Playing One Name by Anirudh Ravichander.”"],
                   ["व्याख्या", "“one name” को Spotify के शीर्षकों से मिलाया जाता है; “jailer” केवल खोज का दायरा बढ़ाता है। सबसे उपयुक्त परिणाम एल्बम संदर्भ में चलता है, इसलिए कतार बनी रहती है।"],
               ],
               [4.6, 12.4], hindi=True)

    para(doc, "जाँच वाला एक मामला", size=11, bold=True, hindi=True)
    make_table(doc,
               ["इनपुट में बदलाव", "क्या हुआ और क्या जाँचें"],
               [
                   ["तेज़ हवा में, ईयरफ़ोन के बिना “play believer”",
                    "हवा के झोंके पर VAD खुल सकता है और Whisper कोई असंबंधित शब्द लौटा सकता है। अस्वीकृत आदेश जानबूझकर चुप रहते हैं, इसलिए ऐप कुछ नहीं कर सकता। Last command → Heard देखें: transcript गलत हो तो कलाकार के साथ दोहराएँ (“play believer by imagine dragons”) या ईयरफ़ोन लगाएँ।"],
                   ["केवल फ़िल्म का नाम (“play the song from Jailer”)",
                    "मिलाने के लिए गाने का नाम नहीं है, इसलिए ऐप अनुमान नहीं लगाता और चुप रहता है। गाने का नाम बोलें।"],
               ],
               [5.0, 12.0], hindi=True)

    # 5
    heading(doc, "NLP कैसे लागू किया गया है", hindi=True)
    para(doc,
         "VoiceRiders एक छोटे बोले गए वाक्य को एक Spotify कार्रवाई में बदलता है। भाषा-प्रसंस्करण का काम एक हाइब्रिड "
         "वर्गीकरणकर्ता करता है (TF-IDF + logistic regression, नियमों और fuzzy matching के साथ), फिर इकाई-निष्कर्षण "
         "और विश्वास-सीमा तय करती है कि कार्रवाई हो या चुप रहा जाए।", hindi=True)

    para(doc, "पाठ्यक्रम की अवधारणाएँ और ऐप", size=11, bold=True, hindi=True)
    make_table(doc,
               ["ऐप सुविधा", "NLP अवधारणा", "वास्तविक विधि / घटक", "उपयोगकर्ता को दिखने वाला प्रभाव"],
               [
                   ["आवाज़ पकड़ना", "वाक् पहचान", "ऊर्जा VAD + whisper.rn से Whisper base.en, फ़ोन पर", "Heard पंक्ति में transcript"],
                   ["इरादा समझना", "पाठ वर्गीकरण", "TF-IDF + logistic regression (65%) और नियम/fuzzy (35%)", "Intent पंक्ति में PLAY_SONG आदि"],
                   ["गाना / कलाकार / फ़िल्म", "इकाई-निष्कर्षण", "साफ़ टोकन, “by” और “from” के पैटर्न, संख्या-शब्द सुरक्षित", "Spotify खोज को नाम और संकेत"],
                   ["गाना मिलाना", "स्ट्रिंग समानता और रैंकिंग", "Soundex, Jaro-Winkler, Levenshtein, transliteration, popularity", "सही गाना; कोई अनजाना गाना नहीं"],
                   ["कार्रवाई या चुप्पी", "विश्वास स्कोर", "ASR + intent + fuzzy + context, सीमा 0.60, शोर फ़िल्टर", "Decision में execute या चुप्पी"],
                   ["हवा और सड़क का शोर", "सिग्नल प्रीप्रोसेसिंग", "ऊर्जा VAD, noise floor, ज्ञात शोर शब्द", "झोंके पर कोई बोला गया प्रॉम्प्ट नहीं"],
               ],
               [3.4, 3.4, 6.4, 3.8], hindi=True, font_size=8.4)

    para(doc, "एक सुविधा विस्तार से: नाम से गाना", size=11, bold=True, hindi=True)
    make_table(doc,
               ["चरण", "क्या होता है"],
               [
                   ["इनपुट की तैयारी",
                    "छोटे अक्षर, विराम-चिह्न हटाए जाते हैं, वर्गीकरणकर्ता के लिए बोले गए अंक जोड़े जाते हैं, पर गाने के शीर्षक में शब्द पहले जैसे रहते हैं (“one name”, “1 name” नहीं)। “track” और “song” जैसे समानार्थी एक रूप में आते हैं; शीर्षक में stop-words रहते हैं (“shape of you”)।"],
                   ["प्रसंस्करण",
                    "वर्गीकरणकर्ता PLAY_SONG लौटाता है। इकाइयाँ शीर्षक = “one name” और फ़िल्म = “jailer” निकालती हैं। Spotify में शीर्षक और फ़िल्म-संकेत से खोज होती है; उम्मीदवारों को शीर्षक-समानता और popularity से क्रम दिया जाता है, इसलिए “One Name” जीतता है।"],
                   ["इंटरफ़ेस में आउटपुट",
                    "Dispatcher गाना चुनी हुई प्लेलिस्ट या उसके एल्बम में शुरू करता है, “Playing One Name by Anirudh Ravichander” बोलता है, और Now playing तथा Last command कार्ड बदलता है।"],
               ],
               [4.0, 13.0], hindi=True)

    para(doc, "टीम ने क्या बनाया", size=11, bold=True, hindi=True)
    make_table(doc,
               ["घटक", "योगदान"],
               [
                   ["टीम का कार्यान्वयन", "पूरी डिवाइस-आधारित प्रक्रिया, Android वॉइस मॉड्यूल (AudioRecord इनपुट, डिवाइस वॉल्यूम, foreground service), Ride Mode UI, Spotify एकीकरण और मूल्यांकन हार्नेस।"],
                   ["पुनः उपयोग किए घटक", "whisper.rn के ज़रिए Whisper base.en; खोज और प्लेबैक के लिए Spotify Web API; प्रशिक्षण के लिए scikit-learn का TF-IDF + logistic regression, model.json में निर्यात; ऐप के लिए Expo/React Native।"],
                   ["प्रशिक्षण डेटा", "177 छोटे आदेश (123 प्रशिक्षण / 54 परीक्षण); intent वर्गीकरणकर्ता की परीक्षण-सटीकता 0.852।"],
               ],
               [4.0, 13.0], hindi=True)

    # 6
    heading(doc, "NLP कार्यप्रवाह आरेख", hindi=True)
    para(doc, "एक उपयोगकर्ता क्रिया एक दिखने वाले परिणाम में बदलती है। तीर दिखाते हैं कि घटकों के बीच क्या जाता है; "
              "एकमात्र नेटवर्क कॉल Spotify Web API है।", hindi=True)
    figure(doc, "fig_workflow.png", 17.0,
           "चित्र 4. VoiceRiders प्रक्रिया: एक बोला गया आदेश, Spotify कार्रवाई और बोली गई पुष्टि।", hindi=True)

    para(doc, "आरेख में एक इनपुट का मार्ग", size=11, bold=True, hindi=True)
    make_table(doc,
               ["प्रवाह का बिंदु", "इस बार"],
               [
                   ["इनपुट", "माइक्रोफ़ोन ने “play One Name from Jailer” को एक utterance के रूप में पकड़ा।"],
                   ["मध्यवर्ती चरण",
                    "VAD → 16 kHz WAV → Whisper टेक्स्ट “play one name from jailer” → सामान्यीकरण → TF-IDF/LogReg + नियम → PLAY_SONG 0.87 → शीर्षक “one name”, फ़िल्म “jailer” → confidence 0.87, execute → फ़िल्म-संकेत के साथ Spotify खोज → “One Name” (Anirudh Ravichander)।"],
                   ["अंतिम आउटपुट", "एल्बम संदर्भ में प्लेबैक शुरू; ऐप “Playing One Name by Anirudh Ravichander” बोलता और दिखाता है; Last command कार्ड निर्णय दर्ज करता है।"],
               ],
               [4.2, 12.8], hindi=True)

    # 7
    heading(doc, "समस्या-समाधान और संदर्भ", hindi=True)
    para(doc, "समस्या-समाधान", size=11, bold=True, hindi=True)
    make_table(doc,
               ["उपयोगकर्ता को क्या दिखता है", "क्या जाँचें", "आगे क्या करें"],
               [
                   ["“Couldn't find <नाम>.”", "Spotify खोज को मिलता-जुलता कुछ नहीं मिला; Heard में गलत वर्तनी हो सकती है।", "नाम और कलाकार साथ बोलें (“play X by Y”) या “from” के साथ फ़िल्म बोलें; Heard में वर्तनी देखें।"],
                   ["झोंके के बाद ऐप चुप", "आदेश शोर मानकर अस्वीकृत हुआ; यह जानबूझकर है।", "कुछ करने की ज़रूरत नहीं। असली आदेश माइक्रोफ़ोन के पास दोहराएँ; ईयरफ़ोन पहनें।"],
                   ["“Connect Spotify first.”", "OAuth सत्र समाप्त या Free खाता।", "Home से फिर जोड़ें; Premium जाँचें।"],
                   ["Spotify पृष्ठ पर “App not allowed”", "परीक्षक का ईमेल Development Mode सूची में नहीं है।", "डेवलपर डैशबोर्ड में ईमेल जोड़ें या स्वीकृत खाता उपयोग करें।"],
                   ["आवाज़ नहीं बदलती", "आउटपुट Bluetooth हो सकता है जिसकी अपनी आवाज़ है, या फ़ोन सीमा पर है।", "Test: one step louder/quieter दबाएँ और trace देखें; फ़ोन के भौतिक बटन आज़माएँ; हेडसेट के लिए “Call audio” चालू करें।"],
                   ["स्पीच मॉडल नहीं है", "एक बार का डाउनलोड पूरा नहीं हुआ।", "मॉडल कार्ड खोलकर फिर डाउनलोड करें; ऐप खुला रखें।"],
                   ["हेडसेट माइक्रोफ़ोन उपयोग नहीं होता", "Bluetooth माइक केवल कॉल रूट पर दिखते हैं।", "हेडसेट के लिए “Call audio” चालू करें, फिर Ride Mode में Re-detect microphone दबाएँ।"],
               ],
               [4.6, 5.8, 6.6], hindi=True, font_size=8.6)

    para(doc, "सीमाएँ और ज़िम्मेदार उपयोग", size=11, bold=True, hindi=True)
    make_table(doc,
               ["ज्ञात सीमा", "उपयोगकर्ता क्या जाँचें"],
               [
                   ["हवा, पास की बातचीत या फ़ोन स्पीकर का संगीत गलत या अस्वीकृत transcript दे सकता है।",
                    "ईयरफ़ोन या हेलमेट कॉम्स उपयोग करें; Last command → Heard देखें; कलाकार के साथ दोहराएँ। कमज़ोर मिलान पर ऐप अनुमान नहीं लगाता।"],
                   ["Spotify Development Mode में 5 खातों की सीमा; Extended Quota Mode सूची हटा देता है।",
                    "हर परीक्षक का ईमेल उनके Spotify खाते वाला हो और Premium हो। मंज़ूरी तक बैच बदलते रहें।"],
                   ["केवल Android। कुछ निर्माताओं की स्किन (vivo/OriginOS, MIUI, Samsung) बैकग्राउंड ऑडियो और Bluetooth माइक अलग तरह से संभालती हैं।",
                    "बैकग्राउंड चलाने की अनुमति दें, हेडसेट के लिए Call audio चालू करें, और Re-detect microphone दबाएँ।"],
                   ["पहचान डिवाइस पर और ऑफ़लाइन है; मॉडल लगभग 140 MB।",
                    "एक बार Wi-Fi पर डाउनलोड करें। प्रकाशित फ़ाइल बदलने पर नया मॉडल अपने आप दिखाया जाता है।"],
               ],
               [8.2, 8.8], hindi=True, font_size=8.6)

    para(doc, "उपयोगकर्ता इनपुट का संभालना", size=11, bold=True, hindi=True)
    para(doc,
         "आदेश फ़ोन पर Whisper से टेक्स्ट में बदले जाते हैं; ऑडियो कहीं अपलोड नहीं होता। Spotify OAuth टोकन केवल "
         "Android की एन्क्रिप्टेड स्टोरेज में रहते हैं, और VoiceRiders का कोई सर्वर नहीं है। नेटवर्क अनुरोध Spotify "
         "(प्लेबैक और खोज), रीडायरेक्ट के लिए OAuth रिले, और मॉडल डाउनलोड के समय मॉडल होस्ट तक जाते हैं। संवेदनशील "
         "जानकारी न बोलें: कोई भी utterance टेक्स्ट में बदलकर उस सत्र के Last command कार्ड में दिख सकता है।", hindi=True)

    para(doc, "शब्दावली और संदर्भ", size=11, bold=True, hindi=True)
    make_table(doc,
               ["शब्द", "सरल अर्थ"],
               [
                   ["VAD", "आवाज़-सक्रियता पहचान: तय करता है कि ध्वनि का एक झोंका एक utterance है।"],
                   ["ASR", "स्वचालित वाक् पहचान: ऑडियो को टेक्स्ट में बदलता है (यहाँ Whisper)।"],
                   ["Intent", "सवार क्या करना चाहता है, जैसे PLAY_SONG या NEXT_SONG।"],
                   ["Entity", "वाक्य का उपयोगी अंश, जैसे गाने का नाम या कलाकार।"],
                   ["TF-IDF", "शब्दों को महत्व के अनुसार संख्याओं में बदलने की विधि।"],
                   ["Logistic regression", "उन संख्याओं से intent की संभावना निकालने वाला वर्गीकरणकर्ता।"],
                   ["Confidence", "प्रक्रिया का विश्वास; 0.60 से कम होने पर ऐप चुप रहता है।"],
                   ["Transliteration key", "रोमन लिखे भारतीय शीर्षकों के लिए वर्तनी-सामान्य कुंजी (Kesaria → Kesariya)।"],
                   ["Soundex", "ध्वन्यात्मक कोड; सावधानी से, ताकि असंबंधित लंबे शब्द न मिलें।"],
               ],
               [4.4, 12.6], hindi=True, font_size=8.6)

    para(doc, "संदर्भ: Spotify Web API (developer.spotify.com/documentation/web-api); whisper.cpp और whisper.rn "
              "(github.com/ggerganov/whisper.cpp, github.com/mybigday/whisper.rn); Expo SDK दस्तावेज़ "
              "(docs.expo.dev); scikit-learn गाइड (scikit-learn.org); परियोजना के src/nlp/fuzzyMatcher में "
              "Jaro-Winkler और Soundex।", size=9, color=MUTED, hindi=True)

    para(doc, "सहायता और संस्करण इतिहास", size=11, bold=True, hindi=True)
    make_table(doc,
               ["सहायता", "संस्करण इतिहास"],
               [
                   ["[टीम का ईमेल] — सुविधा, कोई गैर-संवेदनशील उदाहरण आदेश और देखा गया परिणाम लिखें।",
                    "1.0 · दिसंबर 2026 · पहला द्विभाषी संस्करण: सेटअप, मार्गदर्शन, NLP अध्याय, कार्यप्रवाह आरेख और समस्या-समाधान।"],
               ],
               [8.4, 8.6], hindi=True)


# --------------------------------------------------------------------------- #
# build + PDF
# --------------------------------------------------------------------------- #
def build() -> None:
    doc = setup_document()
    title_page_en(doc)

    en_sections(doc)
    title_page_hi(doc)
    hi_sections(doc)

    doc.save(DOCX)
    print("saved", DOCX)

    # Update fields and export PDF with Word.
    import win32com.client  # type: ignore

    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        document = word.Documents.Open(DOCX)
        document.Fields.Update()
        if document.TablesOfContents.Count > 0:
            document.TablesOfContents(1).Update()
        document.SaveAs2(DOCX, FileFormat=16)  # wdFormatDocumentDefault
        document.ExportAsFixedFormat(PDF, 17)  # wdExportFormatPDF
        document.Close(False)
    finally:
        word.Quit()
    print("saved", PDF)


if __name__ == "__main__":
    build()

