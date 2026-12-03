"""Draw the README pictures: the header placeholder and the C4 diagrams (levels 1-2).

    python docs/images/make_diagrams.py

Writes the SVG sources next to this file and, if Microsoft Edge is installed, a PNG of each
(rendered at twice the size). Edit the texts and coordinates below and run it again.
Facts on the pictures come from src/main.cpp, scripts/serial_chat.py and platformio.ini.
"""
from __future__ import annotations

import html
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FONT = "'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
MONO = "Consolas, 'Cascadia Mono', 'Courier New', monospace"

# C4 colours (the usual ones from the C4 model's examples)
PERSON = "#08427b"
SYSTEM = "#1168bd"
CONTAINER = "#438dd5"
COMPONENT = "#85bbf0"
EXTERNAL = "#8a8a8a"
LINE = "#5f6b7a"


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def wrap(text: str, width: float, size: float, factor: float = 0.53) -> list[str]:
    """Greedy word wrap by an estimate of the average glyph width."""
    max_chars = max(4, int(width / (size * factor)))
    out, cur = [], ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > max_chars:
            out.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    if cur:
        out.append(cur)
    return out


class Svg:
    def __init__(self, w: int, h: int, bg: str = "#ffffff", border: bool = True):
        self.w, self.h = w, h
        self.parts: list[str] = []
        self.defs = f"""<defs>
  <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse">
    <path d="M0 0L10 5L0 10Z" fill="{LINE}"/></marker>
  <marker id="arrT" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
    <path d="M0 0L10 5L0 10Z" fill="#5eead4"/></marker>
  <filter id="sh" x="-10%" y="-10%" width="120%" height="130%">
    <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#0b1220" flood-opacity="0.18"/></filter>
</defs>"""
        if border:
            self.add(f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="18" fill="{bg}" stroke="#d6dde6"/>')
        else:
            self.add(f'<rect width="{w}" height="{h}" fill="{bg}"/>')

    def add(self, s: str) -> None:
        self.parts.append(s)

    def text(self, x, y, s, size=15, fill="#1f2937", weight=400, anchor="start", opacity=1.0, mono=False):
        family = f' font-family="{MONO}"' if mono else ""
        self.add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
                 f'text-anchor="{anchor}" opacity="{opacity}"{family}>{esc(s)}</text>')

    def block(self, cx, cy, name, kind, desc, w, fg="#ffffff", name_size=17, desc_size=14):
        """Name, [kind], description, centred on (cx, cy)."""
        lines = [(name, name_size, 700, 1.0)]
        lines += [(k, 13, 400, 0.85) for k in wrap(kind, w, 13)]
        d = wrap(desc, w, desc_size) if desc else []
        heights = [name_size * 1.3] + [13 * 1.35] * (len(lines) - 1) + ([6] if d else []) + [desc_size * 1.35] * len(d)
        y = cy - sum(heights) / 2 + name_size
        for i, (s, size, wt, op) in enumerate(lines):
            self.text(cx, y, s, size, fg, wt, "middle", op)
            y += 13 * 1.35 if i < len(lines) - 1 else 0
        y += 6 + desc_size * 1.35 if d else 0
        for s in d:
            self.text(cx, y, s, desc_size, fg, 400, "middle", 0.95)
            y += desc_size * 1.35

    def box(self, x, y, w, h, name, kind, desc, fill, fg="#ffffff", dashed=False, rx=12):
        dash = ' stroke-dasharray="7 5"' if dashed else ""
        stroke = "#5f6b7a" if dashed else fill
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" '
                 f'stroke-width="1.5"{dash} filter="url(#sh)"/>')
        self.block(x + w / 2, y + h / 2, name, kind, desc, w - 28, fg)

    def person(self, cx, top, w, h, name, kind, desc, fill=PERSON):
        r = 27
        self.add(f'<circle cx="{cx}" cy="{top + r}" r="{r}" fill="{fill}" filter="url(#sh)"/>')
        self.add(f'<rect x="{cx - w / 2}" y="{top + 2 * r - 4}" width="{w}" height="{h}" rx="26" fill="{fill}" filter="url(#sh)"/>')
        self.block(cx, top + 2 * r - 4 + h / 2, name, kind, desc, w - 32)

    def boundary(self, x, y, w, h, name, kind):
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#f5f8fc" stroke="#7a8796" '
                 f'stroke-width="1.5" stroke-dasharray="9 6"/>')
        self.text(x + 18, y + h - 34, name, 16, "#334155", 700)
        self.text(x + 18, y + h - 15, kind, 13, "#475569")

    def arrow(self, pts, label="", tech="", lx=None, ly=None, anchor="middle", dashed=False, width=230, marker="arr",
              color=LINE, label_color="#334155", bg=False):
        d = "M" + "L".join(f"{px} {py}" for px, py in pts)
        dash = ' stroke-dasharray="6 5"' if dashed else ""
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.6"{dash} marker-end="url(#{marker})"/>')
        if label:
            if lx is None:
                (ax, ay), (bx, by) = pts[len(pts) // 2 - 1], pts[len(pts) // 2]
                lx, ly = (ax + bx) / 2, (ay + by) / 2 - 8
            y = ly
            lines = wrap(label, width, 13.5)
            techs = wrap(f"[{tech}]", width, 12.5) if tech else []
            if bg:
                longest = max(len(x) for x in lines + techs) * 13.5 * 0.55
                bx = lx - longest / 2 if anchor == "middle" else (lx if anchor == "start" else lx - longest)
                n = len(lines) + len(techs)
                self.add(f'<rect x="{bx - 6}" y="{ly - 14}" width="{longest + 12}" height="{n * 17 + 4}" rx="4" fill="#ffffff"/>')
            for s in lines:
                self.text(lx, y, s, 13.5, label_color, 600, anchor)
                y += 17
            for s in techs:
                self.text(lx, y, s, 12.5, "#64748b", 400, anchor)
                y += 16

    def legend(self, x, y, items):
        for fill, label, shape in items:
            if shape == "person":
                self.add(f'<circle cx="{x + 9}" cy="{y - 5}" r="8" fill="{fill}"/>')
            elif shape == "dashed":
                self.add(f'<rect x="{x}" y="{y - 13}" width="18" height="16" rx="4" fill="none" stroke="#5f6b7a" stroke-dasharray="4 3"/>')
            else:
                self.add(f'<rect x="{x}" y="{y - 13}" width="18" height="16" rx="4" fill="{fill}"/>')
            self.text(x + 26, y, label, 13, "#475569")
            x += 34 + len(label) * 6.9

    def save(self, name: str) -> Path:
        body = "\n".join(self.parts)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
               f'height="{self.h}" font-family="{FONT}">\n{self.defs}\n{body}\n</svg>\n')
        p = HERE / f"{name}.svg"
        p.write_text(svg, encoding="utf-8", newline="\n")
        return p


# ---------------------------------------------------------------- header (placeholder until a picture is made)

def header() -> Path:
    s = Svg(1280, 420, bg="#0e1628", border=False)
    s.text(56, 64, "ESP32-S3 · USB HID BRIDGE", 15, "#5eead4", 600)
    s.text(56, 108, "Text in, keystrokes out", 38, "#f8fafc", 700)
    s.text(56, 142, "Send a plain-text line to a virtual COM port; the board performs it as a real USB keyboard and mouse.",
           17, "#cbd5e1")

    # 1: console with commands
    s.add('<rect x="56" y="186" width="380" height="190" rx="14" fill="#0b1220" stroke="#334155" stroke-width="2"/>')
    for i, c in enumerate(("#f87171", "#fbbf24", "#34d399")):
        s.add(f'<circle cx="{78 + i * 18}" cy="206" r="5" fill="{c}"/>')
    s.text(146, 211, "serial_chat.py · COM port", 12, "#94a3b8")
    lines = [("> type Hello from ESP32-S3", "#e2e8f0"), ("OK: typed 19 chars", "#34d399"),
             ("> combo ctrl+c", "#e2e8f0"), ("> moveto 16384 16384", "#e2e8f0"), ("> click", "#e2e8f0")]
    for i, (t, col) in enumerate(lines):
        s.text(76, 246 + i * 26, t, 16, col, 400, mono=True)

    # arrow: text lines over USB CDC
    s.arrow([(452, 282), (556, 282)], marker="arrT", color="#5eead4")
    s.text(504, 268, "text lines", 12, "#5eead4", 600, "middle")
    s.text(504, 304, "USB CDC", 12, "#94a3b8", 400, "middle")

    # 2: the board (LOLIN S3 Mini, top view)
    bx, by = 572, 206
    s.add(f'<rect x="{bx}" y="{by}" width="150" height="150" rx="10" fill="#1d4ed8" stroke="#93c5fd" stroke-width="2"/>')
    s.add(f'<rect x="{bx + 52}" y="{by - 14}" width="46" height="22" rx="6" fill="#cbd5e1" stroke="#64748b"/>')
    s.add(f'<rect x="{bx + 40}" y="{by + 42}" width="70" height="70" rx="6" fill="#0f172a" stroke="#475569"/>')
    s.text(bx + 75, by + 82, "ESP32-S3", 12, "#e2e8f0", 600, "middle")
    s.add(f'<circle cx="{bx + 125}" cy="{by + 125}" r="7" fill="#34d399"/>')
    for k in range(8):
        s.add(f'<circle cx="{bx + 12}" cy="{by + 22 + k * 15}" r="3" fill="#fbbf24"/>')
        s.add(f'<circle cx="{bx + 138}" cy="{by + 22 + k * 15}" r="3" fill="#fbbf24"/>')
    s.text(bx + 75, by + 176, "LOLIN S3 Mini", 13, "#cbd5e1", 600, "middle")

    # arrow: USB HID
    s.arrow([(738, 282), (842, 282)], marker="arrT", color="#5eead4")
    s.text(790, 268, "USB HID", 12, "#5eead4", 600, "middle")
    s.text(790, 304, "no drivers", 12, "#94a3b8", 400, "middle")

    # 3: keyboard and mouse
    kx, ky = 862, 236
    s.add(f'<rect x="{kx}" y="{ky}" width="260" height="96" rx="10" fill="#131d33" stroke="#64748b" stroke-width="2"/>')
    for row in range(3):
        for col in range(10):
            s.add(f'<rect x="{kx + 12 + col * 24}" y="{ky + 12 + row * 24}" width="20" height="18" rx="3" fill="#334155"/>')
    s.add(f'<rect x="{kx + 60}" y="{ky + 82}" width="140" height="8" rx="3" fill="#334155"/>')
    mx, my = 1160, 226
    s.add(f'<rect x="{mx}" y="{my}" width="64" height="104" rx="32" fill="#131d33" stroke="#64748b" stroke-width="2"/>')
    s.add(f'<path d="M{mx + 32} {my}V{my + 40}M{mx} {my + 40}H{mx + 64}" stroke="#64748b" stroke-width="2"/>')
    s.add(f'<rect x="{mx + 28}" y="{my + 12}" width="8" height="16" rx="4" fill="#5eead4"/>')
    s.text(1040, 376, "the host sees a keyboard and a mouse", 13, "#cbd5e1", 600, "middle")
    return s.save("header")


# ---------------------------------------------------------------- C4 level 1: system context

def context() -> Path:
    s = Svg(1200, 700)
    s.text(36, 48, "Level 1 · System context", 22, "#0f172a", 700)
    s.text(36, 74, "Who drives the bridge and what it drives.", 15, "#475569")
    s.person(160, 130, 250, 132, "Operator", "[Person]", "Types commands in the console, or writes a script that sends them.")
    s.box(35, 440, 250, 170, "Your automation script", "[Software System: any language with a serial library]",
          "Test runner, macro pad, switch access, KVM control.", EXTERNAL)
    s.box(450, 270, 290, 190, "USB HID bridge", "[Software System: ESP32-S3 firmware + Python console]",
          "Turns plain-text command lines into real USB keyboard and mouse input.", SYSTEM)
    s.box(900, 260, 270, 210, "Host computer", "[Software System: Windows, macOS or Linux; USB host]",
          "Sees a USB keyboard, a mouse and a COM port; the focused application gets the input.", EXTERNAL)
    s.box(450, 540, 290, 120, "PlatformIO + esptool", "[Software System: build tools]",
          "Builds firmware.bin and writes it to the board.", "#ffffff", fg="#475569", dashed=True)
    s.arrow([(285, 250), (450, 320)], "Types commands, reads OK / ERR replies", lx=400, ly=236, width=200)
    s.arrow([(285, 520), (450, 420)], "Writes command lines", "USB CDC serial", lx=360, ly=562, width=150)
    s.arrow([(740, 365), (900, 365)], "Key presses, cursor moves, clicks, scroll", "USB HID, no drivers",
            lx=820, ly=306, width=150)
    s.arrow([(285, 170), (1035, 170), (1035, 260)], "Watches the result on screen", lx=660, ly=158, width=400)
    s.arrow([(595, 540), (595, 460)], "Flashes the firmware", "USB, download mode", lx=610, ly=496, anchor="start",
            dashed=True, width=200)
    s.text(1170, 520, "One USB cable: the console or script", 13.5, "#475569", 400, "end")
    s.text(1170, 538, "usually runs on the same host computer", 13.5, "#475569", 400, "end")
    s.text(1170, 556, "that receives the keyboard and mouse input.", 13.5, "#475569", 400, "end")
    s.legend(780, 676, [(PERSON, "Person", "person"), (SYSTEM, "System in scope", "rect"),
                        (EXTERNAL, "Other system", "rect"), ("", "Build time", "dashed")])
    return s.save("c4-context")


# ---------------------------------------------------------------- C4 level 2: containers

def containers() -> Path:
    s = Svg(1200, 780)
    s.text(36, 48, "Level 2 · Containers", 22, "#0f172a", 700)
    s.text(36, 74, "What runs where: a Python console on the host computer, the firmware on the board.", 15, "#475569")
    s.boundary(320, 100, 500, 650, "USB HID bridge", "[Software System]")
    s.person(160, 110, 240, 122, "Operator", "[Person]", "Types commands.")
    s.box(40, 470, 240, 160, "Your automation script", "[Software System: any language]",
          "Sends the same command lines.", EXTERNAL)
    s.box(360, 130, 420, 170, "Host console", "[Container: Python 3, pyserial; scripts/serial_chat.py]",
          "Finds the board's COM port by USB vendor ID 0x303A, sends each typed line, prints the replies.", CONTAINER)
    s.box(360, 410, 420, 250, "Firmware", "[Container: C++, Arduino-ESP32, TinyUSB; src/main.cpp on the LOLIN S3 Mini]",
          "Reads command lines from the CDC port, checks the arm interlock, presses keys and moves the mouse. "
          "Timed holds and sequences run without blocking; a deadman releases held keys after 5 s idle; "
          "the RGB LED blinks green on OK, red on ERR.", CONTAINER)
    s.box(920, 400, 250, 220, "Host computer", "[Software System: USB host]",
          "Enumerates one composite device: a COM port, a keyboard, a relative mouse, an absolute mouse.", EXTERNAL)
    s.arrow([(280, 200), (360, 200)], "Types", "keyboard", lx=320, ly=228, width=80, bg=True)
    s.arrow([(570, 300), (570, 410)], "Command lines; OK / ERR replies", "USB CDC, 115200 baud, lines up to 240 chars",
            lx=584, ly=345, anchor="start", width=230)
    s.arrow([(280, 550), (360, 550)], "Lines", "USB CDC", lx=320, ly=578, width=80, bg=True)
    s.arrow([(780, 510), (920, 510)], "Input", "USB HID", lx=870, ly=478, width=90)
    s.text(1040, 660, "HID report IDs on one interface:", 13, "#475569", 600, "middle")
    s.text(1040, 678, "keyboard 1 · mouse 2 · absolute mouse 10", 13, "#475569", 400, "middle")
    s.legend(36, 766, [(PERSON, "Person", "person"), (EXTERNAL, "Other system", "rect"), (CONTAINER, "Container", "rect")])
    return s.save("c4-containers")


def render(svg: Path) -> None:
    edge = shutil.which("msedge") or next((p for p in [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"] if Path(p).exists()), None)
    if not edge:
        print(f"{svg.name}: no Edge found, PNG not made")
        return
    vb = svg.read_text(encoding="utf-8").split('viewBox="')[1].split('"')[0].split()
    w, h = int(float(vb[2])), int(float(vb[3]))
    png = svg.with_suffix(".png")
    before = png.stat().st_mtime if png.exists() else 0
    with tempfile.TemporaryDirectory() as profile:  # own profile: never attach to an Edge that is already open
        try:
            subprocess.run([edge, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                            f"--user-data-dir={profile}", f"--window-size={w},{h}", f"--screenshot={png}",
                            svg.as_uri()], check=False, capture_output=True, timeout=90)
        except subprocess.TimeoutExpired:
            print(f"{png.name}: Edge did not finish in 90 s")
    for _ in range(40):  # the Edge launcher may return before the screenshot is written
        if png.exists() and png.stat().st_mtime > before:
            break
        time.sleep(0.25)
    ok = png.exists() and png.stat().st_mtime > before
    print(f"{png.name}: {'ok' if ok else 'failed'}")


if __name__ == "__main__":
    for make in (header, context, containers):
        render(make())
