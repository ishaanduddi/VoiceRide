"""Replace the generated mock-up images in the filled project manual with real
device screenshots, in place.

The manual DOCX in docs/manual/ carries the team's filled-in details, and
re-running make_project_manual.py would reset them to placeholders. This
script therefore edits the existing DOCX directly:

  * swaps the image bytes of each mock-up figure for a real screenshot
    (docs/screenshots/), and resizes the drawing to the screenshot's aspect;
  * rewrites the captions and walkthrough sentences that describe those
    figures, in English and Hindi, so the text matches what the screenshot shows;
  * updates fields and exports the PDF with Word.

A figure is only swapped while its image is still the original mock-up, and a
text edit only applies while the old sentence is still present, so the script
can be re-run safely (for example after adding a missing screenshot).

Usage:  python tools/swap_manual_screenshots.py
"""

from __future__ import annotations

import hashlib
import io
import os
import re
import shutil
import sys
import zipfile

from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DOCX = os.path.join(ROOT, "docs", "manual", "VoiceRiders-Project-Manual-EN-HI.docx")
PDF = os.path.join(ROOT, "docs", "manual", "VoiceRiders-Project-Manual-EN-HI.pdf")
MOCKS = os.path.join(ROOT, "docs", "manual", "assets")
SHOTS = os.path.join(ROOT, "docs", "screenshots")
EMU_PER_CM = 360000

# mock-up asset -> (screenshot, crop box in screenshot pixels or None)
SWAPS = {
    "fig_setup.png": ("onboarding_setup.jpg", None),
    "fig_home.png": ("home.jpg", None),
    "fig_ride_listen.png": ("ride_listening.jpg", None),
    # the "Last command" card only, cut from the executed-command screenshot
    "fig_intent.png": ("ride_success_card.jpg", (18, 566, 612, 954)),
    "fig_ride_result.png": ("ride_playing.jpg", None),
}

# (old text, new text, screenshot the new text describes)
TEXT = [
    # Figure 2 - home
    ("Figure 2. Home screen with Spotify connected, the speech model ready and Ride Mode available.",
     "Figure 2. Home screen with Spotify connected (Premium), a playlist selected and Ride Mode ready to start.",
     "home.jpg"),
    ("चित्र 2. Home स्क्रीन — Spotify जुड़ा है, स्पीच मॉडल तैयार है और Ride Mode उपलब्ध है।",
     "चित्र 2. Home स्क्रीन — Spotify जुड़ा है (Premium), प्लेलिस्ट चुनी गई है और Ride Mode शुरू करने के लिए तैयार है।",
     "home.jpg"),
    # Walkthrough - English
    ("This walkthrough plays one real song end to end: “One Name” from the film Jailer.",
     "This walkthrough plays one real song end to end: “One Name” from the film Jailer 2.",
     "ride_success_card.jpg"),
    ("Open Ride Mode and say the command in one breath: “play One Name from Jailer”.",
     "Open Ride Mode and say the command in one breath: “play One Name”.",
     "ride_success_card.jpg"),
    ("the decision must be execute. “from Jailer” is treated as an album hint, not part of the title.",
     "the decision must be execute. In this run Whisper heard “play one name”, the intent was PLAY_SONG and "
     "the confidence 0.60 met the threshold, so the command executed.",
     "ride_success_card.jpg"),
    ("Figure 3b. Last command: Heard “play one name from jailer”, intent PLAY_SONG, confidence 0.87, decision execute.",
     "Figure 3b. Last command: Heard “play one name”, intent PLAY_SONG, confidence 0.60, decision execute, "
     "and the spoken response.",
     "ride_success_card.jpg"),
    ("The spoken reply says “Playing One Name by Anirudh Ravichander”, the Now playing row shows the track,",
     "The spoken reply says “Playing One Name (From “Jailer 2”) by Anirudh Ravichander, Super Subu.”, the "
     "Current track row shows the song and Playback reads Playing,",
     "ride_playing.jpg"),
    ("Figure 3c. The result for the input in Figure 3a: the track is playing and the volume step is recorded.",
     "Figure 3c. The result: Ride Mode shows One Name (From “Jailer 2”) as the current track, playing on this phone.",
     "ride_playing.jpg"),
    # Walkthrough - Hindi
    ("यह उदाहरण एक असली गाना शुरू से अंत तक चलाता है: फ़िल्म Jailer का “One Name”।",
     "यह उदाहरण एक असली गाना शुरू से अंत तक चलाता है: फ़िल्म Jailer 2 का “One Name”।",
     "ride_success_card.jpg"),
    ("Ride Mode खोलें और एक साँस में आदेश बोलें: “play One Name from Jailer”।",
     "Ride Mode खोलें और एक साँस में आदेश बोलें: “play One Name”।",
     "ride_success_card.jpg"),
    ("decision execute होना चाहिए। “from Jailer” को एल्बम संकेत माना जाता है, गाने के नाम का हिस्सा नहीं।",
     "decision execute होना चाहिए। इस उदाहरण में Whisper ने “play one name” सुना, intent PLAY_SONG रहा और "
     "confidence 0.60 सीमा तक पहुँचा, इसलिए आदेश execute हुआ।",
     "ride_success_card.jpg"),
    ("चित्र 3b. Last command: Heard “play one name from jailer”, intent PLAY_SONG, confidence 0.87, decision execute।",
     "चित्र 3b. Last command: Heard “play one name”, intent PLAY_SONG, confidence 0.60, decision execute, "
     "और बोला गया जवाब।",
     "ride_success_card.jpg"),
    ("आवाज़ में जवाब आता है “Playing One Name by Anirudh Ravichander”, Now playing पंक्ति में गाना दिखता है,",
     "आवाज़ में जवाब आता है “Playing One Name (From “Jailer 2”) by Anirudh Ravichander, Super Subu.”, "
     "Current track पंक्ति में गाना दिखता है और Playback में Playing लिखा आता है,",
     "ride_playing.jpg"),
    ("चित्र 3c. चित्र 3a के इनपुट का परिणाम: गाना चल रहा है और वॉल्यूम का कदम दर्ज है।",
     "चित्र 3c. परिणाम: Ride Mode में One Name (From “Jailer 2”) current track के रूप में दिखता है और इसी फ़ोन पर चल रहा है।",
     "ride_playing.jpg"),
]


def md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def xml_escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def xml_unescape(text: str) -> str:
    return text.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&amp;", "&")


def replace_in_paragraph(doc: str, old: str, new: str, ready: bool) -> tuple[str, str]:
    """Replace text inside one <w:p>, even when Word has split it across runs.

    The paragraph's whole text is rewritten into its first <w:t> (keeping that
    run's formatting) and the other text nodes are emptied.
    """
    for match in re.finditer(r"<w:p[ >].*?</w:p>", doc, flags=re.S):
        para = match.group(0)
        nodes = list(re.finditer(r"(<w:t(?: [^>]*)?>)([^<]*)(</w:t>)", para))
        text = "".join(xml_unescape(n.group(2)) for n in nodes)
        if old not in text:
            continue
        if not ready:
            return doc, "waiting"
        replaced = text.replace(old, new, 1)
        out, last = [], 0
        for i, n in enumerate(nodes):
            out.append(para[last:n.start()])
            value = xml_escape(replaced) if i == 0 else ""
            out.append('<w:t xml:space="preserve">' + value + n.group(3))
            last = n.end()
        out.append(para[last:])
        return doc[:match.start()] + "".join(out) + doc[match.end():], "edited"
    return doc, "absent"


def main() -> int:
    mock_hash = {md5(open(os.path.join(MOCKS, name), "rb").read()): name for name in SWAPS}
    with zipfile.ZipFile(DOCX) as zin:
        entries = {info.filename: zin.read(info.filename) for info in zin.infolist()}
        order = [info for info in zin.infolist()]

    rels = entries["word/_rels/document.xml.rels"].decode("utf-8")
    doc = entries["word/document.xml"].decode("utf-8")

    swapped, pending = [], []
    for rid, target in re.findall(r'Id="(rId\d+)"[^>]*Target="(media/[^"]+)"', rels):
        part = "word/" + target
        mock = mock_hash.get(md5(entries[part]))
        if mock is None:
            continue  # already swapped, or not a mock-up
        shot, crop = SWAPS[mock]
        shot_path = os.path.join(SHOTS, shot)
        if not os.path.exists(shot_path):
            pending.append(f"{mock} (needs docs/screenshots/{shot})")
            continue
        img = Image.open(shot_path).convert("RGB")
        if crop:
            img = img.crop(crop)
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        entries[part] = buf.getvalue()
        ratio = img.height / img.width

        def resize(match: re.Match) -> str:
            cx, cy = int(match.group(1)), int(match.group(2))
            if crop:  # wide card: keep the width
                new_cx, new_cy = cx, int(cx * ratio)
            else:  # tall phone screenshot: same height as the mock-up, so pagination holds
                new_cy = cy
                new_cx = int(new_cy / ratio)
            return match.group(0).replace(f'cx="{cx}" cy="{cy}"', f'cx="{new_cx}" cy="{new_cy}"')

        # every drawing that embeds this image: <wp:extent> and <a:ext> of the same <w:drawing>
        def fix_drawing(m: re.Match) -> str:
            block = m.group(0)
            if f'r:embed="{rid}"' not in block:
                return block
            return re.sub(r'(?:wp:extent|a:ext) cx="(\d+)" cy="(\d+)"', resize, block)

        doc = re.sub(r"<w:drawing>.*?</w:drawing>", fix_drawing, doc, flags=re.S)
        swapped.append(f"{mock} -> {shot}")

    edited, waiting = 0, 0
    for old, new, shot in TEXT:
        doc, status = replace_in_paragraph(doc, old, new, os.path.exists(os.path.join(SHOTS, shot)))
        edited += status == "edited"
        waiting += status == "waiting"

    if not swapped and not edited:
        print("nothing to change")
        for p in pending:
            print("pending:", p)
        return 0

    entries["word/document.xml"] = doc.encode("utf-8")
    tmp = DOCX + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in order:
            zout.writestr(info, entries[info.filename])
    shutil.move(tmp, DOCX)
    for line in swapped:
        print("swapped:", line)
    print(f"text edits applied: {edited}")
    for p in pending:
        print("pending:", p)
    if waiting:
        print(f"text edits waiting for screenshots: {waiting}")

    import win32com.client  # type: ignore

    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        document = word.Documents.Open(DOCX)
        document.Fields.Update()
        for i in range(1, document.TablesOfContents.Count + 1):
            document.TablesOfContents(i).Update()
        document.SaveAs2(DOCX, FileFormat=16)
        document.ExportAsFixedFormat(PDF, 17)
        document.Close(False)
    finally:
        word.Quit()
    print("saved", DOCX)
    print("saved", PDF)
    return 0


if __name__ == "__main__":
    sys.exit(main())
