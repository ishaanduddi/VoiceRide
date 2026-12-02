"""Generate the figures for the VoiceRiders project manual.

Pillow here has no Raqm, so the images use English labels only (the app UI is
English); the Hindi manual reuses them with Hindi captions.
"""

from __future__ import annotations

import os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "manual", "assets")
os.makedirs(OUT, exist_ok=True)

BG = "#0B1220"
SURFACE = "#131C2E"
SURFACE_ALT = "#1B2740"
BORDER = "#22304A"
TEXT = "#F5F7FA"
MUTED = "#93A1B8"
GREEN = "#1DB954"
ACCENT = "#38BDF8"
WARNING = "#F59E0B"
RED = "#EF4444"

FONT_DIR = r"C:\Windows\Fonts"
F_REG = os.path.join(FONT_DIR, "segoeui.ttf")
F_BOLD = os.path.join(FONT_DIR, "segoeuib.ttf")
F_SEMI = os.path.join(FONT_DIR, "seguisb.ttf")


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def wrap(draw: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textlength(candidate, font=f) <= width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def phone_canvas(title: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (900, 1280), BG)
    d = ImageDraw.Draw(img)
    # subtle border
    d.rectangle([0, 0, 899, 1279], outline="#1A263C", width=2)
    # status bar
    d.text((40, 28), "9:06", font=font(F_SEMI, 24), fill=TEXT)
    d.text((748, 28), "5G", font=font(F_SEMI, 20), fill=TEXT)
    d.rectangle([790, 30, 832, 52], outline=TEXT, width=2)
    d.rectangle([794, 34, 818, 48], fill=GREEN)
    d.rectangle([833, 38, 838, 44], fill=TEXT)
    d.text((40, 78), title, font=font(F_BOLD, 42), fill=TEXT)
    return img, d


def card(d: ImageDraw.ImageDraw, box: tuple[int, int, int, int], radius: int = 26) -> None:
    d.rounded_rectangle(box, radius=radius, fill=SURFACE, outline=BORDER, width=2)


def pill(d: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, color: str) -> None:
    f = font(F_SEMI, 22)
    w = int(d.textlength(text, font=f)) + 36
    d.rounded_rectangle(
        [xy[0], xy[1], xy[0] + w, xy[1] + 42],
        radius=21,
        fill=SURFACE_ALT,
        outline=color,
        width=2,
    )
    d.text((xy[0] + 18, xy[1] + 9), text, font=f, fill=color)


def check(d: ImageDraw.ImageDraw, cx: int, cy: int, color: str = GREEN, r: int = 21) -> None:
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=3)
    d.line([cx - 9, cy + 1, cx - 2, cy + 9], fill=color, width=4)
    d.line([cx - 2, cy + 9, cx + 11, cy - 8], fill=color, width=4)


def button(d: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str, primary: bool = True) -> None:
    fill = GREEN if primary else SURFACE_ALT
    fg = "#07140C" if primary else TEXT
    d.rounded_rectangle(box, radius=18, fill=fill, outline=fill if primary else BORDER, width=2)
    f = font(F_SEMI, 30)
    tw = d.textlength(text, font=f)
    d.text(((box[0] + box[2] - tw) / 2, box[1] + 22), text, font=f, fill=fg)


def row(d: ImageDraw.ImageDraw, y: int, label: str, value: str, value_color: str = TEXT) -> None:
    d.text((70, y), label, font=font(F_REG, 27), fill=MUTED)
    f = font(F_SEMI, 27)
    w = d.textlength(value, font=f)
    d.text((830 - w, y), value, font=f, fill=value_color)


def make_setup() -> None:
    img, d = phone_canvas("VoiceRiders")
    d.text((40, 130), "Hands-free Spotify for riders.", font=font(F_REG, 28), fill=MUTED)

    # hero row
    pill(d, (40, 190), "Android", ACCENT)
    pill(d, (190, 190), "Spotify Premium", GREEN)

    card(d, (40, 260, 860, 900))
    d.text((70, 292), "Set up once, then ride", font=font(F_BOLD, 36), fill=TEXT)
    d.text((70, 344), "Two things before your first ride.", font=font(F_REG, 25), fill=MUTED)

    # step 1
    check(d, 90, 420)
    d.text((130, 398), "Connect Spotify", font=font(F_SEMI, 29), fill=TEXT)
    d.text((130, 436), "Connected · Ishaan", font=font(F_REG, 23), fill=GREEN)

    # step 2
    check(d, 90, 520)
    d.text((130, 498), "Speech model", font=font(F_SEMI, 29), fill=TEXT)
    d.text((130, 536), "Ready · 141 MB — works offline", font=font(F_REG, 23), fill=GREEN)

    # progress bar filled
    d.rounded_rectangle([70, 600, 830, 612], radius=6, fill=SURFACE_ALT)
    d.rounded_rectangle([70, 600, 830, 612], radius=6, fill=GREEN)
    d.text((70, 630), "One-time download. No audio leaves the phone.", font=font(F_REG, 22), fill=MUTED)
    d.text((70, 690), "Both steps are complete — you're ready.", font=font(F_SEMI, 24), fill=GREEN)

    button(d, (70, 780, 830, 850), "Start Ride Mode")

    d.text((40, 920), "Wear earphones or helmet comms.", font=font(F_SEMI, 26), fill=TEXT)
    d.text((40, 960), "With the phone speaker, the mic hears the music", font=font(F_REG, 23), fill=MUTED)
    d.text((40, 994), "instead of you.", font=font(F_REG, 23), fill=MUTED)

    d.text((40, 1080), "Safety first: keep both hands on the bars.", font=font(F_REG, 23), fill=MUTED)
    img.save(os.path.join(OUT, "fig_setup.png"))


def make_home() -> None:
    img, d = phone_canvas("VoiceRiders")
    pill(d, (40, 140), "Connected · Premium", GREEN)

    card(d, (40, 220, 860, 470))
    d.text((70, 250), "Selected playlist", font=font(F_BOLD, 32), fill=TEXT)
    d.text((70, 300), "No playlist selected", font=font(F_SEMI, 27), fill=TEXT)
    d.text((70, 340), "Play any song by name — a playlist is optional.", font=font(F_REG, 23), fill=MUTED)
    button(d, (70, 390, 400, 446), "Choose a playlist", primary=False)

    card(d, (40, 500, 860, 700))
    d.text((70, 530), "Speech model", font=font(F_BOLD, 31), fill=TEXT)
    row(d, 590, "Status", "Ready · 141 MB", GREEN)
    d.text((70, 635), "Offline recognition — no audio leaves the phone.", font=font(F_REG, 22), fill=MUTED)

    button(d, (40, 740, 860, 816), "Start Ride Mode")

    card(d, (40, 860, 860, 1040))
    d.text((70, 890), "Adaptive Audio Mode", font=font(F_BOLD, 29), fill=TEXT)
    d.text((70, 940), "Raises the volume as the road gets louder.", font=font(F_REG, 22), fill=MUTED)
    d.rounded_rectangle([70, 985, 830, 1005], radius=10, fill=SURFACE_ALT)
    d.rounded_rectangle([70, 985, 760, 1005], radius=10, fill=GREEN)
    d.text((70, 1020), "Optional", font=font(F_REG, 21), fill=MUTED)

    d.text((40, 1120), "Commands: play believer · next song · pause", font=font(F_SEMI, 24), fill=TEXT)
    d.text((40, 1160), "increase volume · set volume to 70", font=font(F_REG, 23), fill=MUTED)
    img.save(os.path.join(OUT, "fig_home.png"))


def make_listen() -> None:
    img, d = phone_canvas("Ride Mode")
    pill(d, (40, 140), "Listening", GREEN)
    pill(d, (200, 140), "Screen off · keeps listening", ACCENT)

    d.ellipse([360, 230, 540, 410], outline=GREEN, width=4)
    # microphone glyph
    d.rounded_rectangle([430, 262, 470, 330], radius=20, outline=GREEN, width=4)
    d.arc([412, 296, 488, 356], 0, 180, fill=GREEN, width=4)
    d.line([450, 356, 450, 382], fill=GREEN, width=4)
    d.line([432, 382, 468, 382], fill=GREEN, width=4)
    d.text((250, 440), "Listening — just speak", font=font(F_SEMI, 32), fill=TEXT)

    card(d, (40, 520, 860, 760))
    d.text((70, 548), "You say", font=font(F_BOLD, 29), fill=TEXT)
    d.rounded_rectangle([70, 595, 830, 690], radius=20, fill=SURFACE_ALT)
    d.text((96, 620), "play One Name from Jailer", font=font(F_REG, 31), fill=TEXT)
    d.text((70, 710), "No buttons. No looking down.", font=font(F_REG, 22), fill=MUTED)

    card(d, (40, 800, 860, 1080))
    d.text((70, 828), "Last command", font=font(F_BOLD, 29), fill=TEXT)
    row(d, 880, "Heard", "play one name from jailer")
    row(d, 928, "Intent", "PLAY_SONG", GREEN)
    row(d, 976, "Confidence", "0.87", GREEN)
    row(d, 1024, "Decision", "execute", GREEN)

    d.text((40, 1160), "The phone listens with the screen off.", font=font(F_REG, 23), fill=MUTED)
    img.save(os.path.join(OUT, "fig_ride_listen.png"))


def make_result() -> None:
    img, d = phone_canvas("Ride Mode")
    pill(d, (40, 140), "Playing", GREEN)
    pill(d, (160, 140), "One Name", ACCENT)

    card(d, (40, 210, 860, 430))
    d.text((70, 240), "Now playing", font=font(F_BOLD, 30), fill=TEXT)
    d.text((70, 300), "One Name", font=font(F_BOLD, 40), fill=TEXT)
    d.text((70, 360), "Anirudh Ravichander · Jailer", font=font(F_REG, 25), fill=MUTED)

    card(d, (40, 470, 860, 760))
    d.text((70, 498), "Volume", font=font(F_BOLD, 29), fill=TEXT)
    row(d, 552, "Hardware step", "8 / 15 (53%)")
    row(d, 600, "Audio route", "Bluetooth headset")
    row(d, 648, "Volume control", "phone hardware steps", GREEN)
    row(d, 696, "Last voice command", "+1 step · 7 → 8 · applied", GREEN)

    card(d, (40, 800, 860, 1000))
    d.text((70, 828), "Response", font=font(F_BOLD, 29), fill=TEXT)
    d.text((70, 884), "Playing One Name", font=font(F_SEMI, 27), fill=TEXT)
    d.text((70, 924), "by Anirudh Ravichander.", font=font(F_SEMI, 27), fill=TEXT)

    d.text((40, 1060), "Music starts, the queue stays, next song works.", font=font(F_REG, 23), fill=MUTED)
    d.text((40, 1100), "The confirmation is spoken through the headset.", font=font(F_REG, 23), fill=MUTED)
    img.save(os.path.join(OUT, "fig_ride_result.png"))


def make_workflow() -> None:
    W, H = 1500, 900
    img = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(img)

    def box(x: int, y: int, w: int, h: int, title: str, body: str, color: str) -> None:
        d.rounded_rectangle([x, y, x + w, y + h], radius=16, fill=color + "18", outline=color, width=3)
        f = font(F_BOLD, 25)
        tw = d.textlength(title, font=f)
        d.text((x + (w - tw) / 2, y + 14), title, font=f, fill="#111827")
        lines = wrap(d, body, font(F_REG, 19), w - 28)
        ty = y + 54
        for line in lines:
            lw = d.textlength(line, font=font(F_REG, 19))
            d.text((x + (w - lw) / 2, ty), line, font=font(F_REG, 19), fill="#374151")
            ty += 24

    def arrow(x1: int, y1: int, x2: int, y2: int, label: str = "") -> None:
        import math
        d.line([x1, y1, x2, y2], fill="#6B7280", width=4)
        angle = math.atan2(y2 - y1, x2 - x1)
        for da in (0.45, -0.45):
            d.line(
                [x2, y2, x2 - 18 * math.cos(angle - da), y2 - 18 * math.sin(angle - da)],
                fill="#6B7280",
                width=4,
            )
        if label:
            f = font(F_REG, 17)
            tw = d.textlength(label, font=f)
            if abs(y2 - y1) < 10:
                lx, ly = (x1 + x2) / 2 - tw / 2, y1 - 30
            else:
                lx, ly = x1 + 12, (y1 + y2) / 2 - 10
            d.text((lx, ly), label, font=f, fill="#4B5563")

    d.text((50, 30), "VoiceRiders — one spoken command, from microphone to music", font=font(F_BOLD, 32), fill="#111827")
    d.text((50, 76), "NLP pipeline implemented in the app (on-device, offline recognition)", font=font(F_REG, 21), fill="#4B5563")

    # Top row: capture and understanding
    top = 150
    box(40, top, 250, 120, "1. VAD", "energy gate finds one utterance", ACCENT)
    box(330, top, 250, 120, "2. Whisper ASR", "16 kHz WAV → text", ACCENT)
    box(620, top, 250, 120, "3. Normalise", "punctuation, numbers, synonyms", ACCENT)
    box(910, top, 250, 120, "4. Intent", "TF-IDF + logistic regression + rules", GREEN)
    box(1200, top, 260, 120, "5. Entities", "title · artist · album · amount", WARNING)

    arrow(290, top + 60, 330, top + 60)
    arrow(580, top + 60, 620, top + 60)
    arrow(870, top + 60, 910, top + 60)
    arrow(1160, top + 60, 1200, top + 60)

    # Second row, right to left
    mid = 390
    box(1200, mid, 260, 120, "6. Confidence", "ASR + intent + fuzzy + context", WARNING)
    box(910, mid, 250, 120, "7. Decision", "execute, or stay silent", WARNING)
    box(620, mid, 250, 120, "8. Dispatcher", "one action per intent", "#8B5CF6")
    box(330, mid, 250, 120, "9. Spotify API", "search, play, skip, volume", "#8B5CF6")
    box(40, mid, 250, 120, "10. Response", "spoken confirmation + card", GREEN)

    arrow(1330, top + 120, 1330, mid, "scored")
    arrow(1200, mid + 60, 1160, mid + 60)
    arrow(910, mid + 60, 870, mid + 60)
    arrow(620, mid + 60, 580, mid + 60)
    arrow(330, mid + 60, 290, mid + 60)

    # Silent branch
    box(860, 620, 250, 110, "Silent reject", "wind, noise, low confidence", RED)
    arrow(1035, mid + 120, 1035, 620, "< 0.60")

    d.text((50, 800), "Implemented on the phone: VAD → Whisper → TF-IDF/LogReg + rules → entities → confidence → dispatcher.", font=font(F_REG, 20), fill="#4B5563")
    d.text((50, 834), "The only network call is to the Spotify Web API; speech never leaves the device.", font=font(F_REG, 20), fill="#4B5563")
    img.save(os.path.join(OUT, "fig_workflow.png"))


def make_intent_crop() -> None:
    """Crop the Last command card out of the listening screen."""
    img = Image.open(os.path.join(OUT, "fig_ride_listen.png"))
    img.crop((20, 780, 880, 1110)).save(os.path.join(OUT, "fig_intent.png"))


if __name__ == "__main__":
    make_setup()
    make_home()
    make_listen()
    make_intent_crop()
    make_result()
    make_workflow()
    print("assets written to", os.path.abspath(OUT))
