"""SVG generators: wiring diagrams, animated block diagrams, animated scope traces,
and a tiny schematic-symbol library. Output renders on GitHub (CSS animations play
inside <img>-embedded SVG)."""
import math
from html import escape

FONT = "font-family='Segoe UI,Helvetica,Arial,sans-serif'"
WIRE = {"5V": "#dc2626", "VCC": "#dc2626", "3.3V": "#f97316", "VIN": "#b91c1c",
        "GND": "#111827"}
SIG = ["#2563eb", "#16a34a", "#9333ea", "#0891b2", "#ca8a04", "#db2777",
       "#4f46e5", "#059669", "#ea580c", "#7c3aed"]


def _t(x, y, s, size=12, anchor="start", fill="#111827", weight="400", extra=""):
    return (f"<text x='{x:.1f}' y='{y:.1f}' font-size='{size}' text-anchor='{anchor}' "
            f"fill='{fill}' font-weight='{weight}' {extra}>{escape(str(s))}</text>")


# --------------------------------------------------------------------------- wiring
def wiring(path, title, mcu, modules, connections):
    """Net-label style wiring diagram (no crossing wires).
    mcu: board name.  modules: list of (name, [pins]).
    connections: list of (module, module_pin, mcu_pin)."""
    mcu_pins = []
    for _, _, p in connections:
        if p not in mcu_pins:
            mcu_pins.append(p)
    order = {"5V": 0, "3.3V": 1, "VIN": 2, "GND": 3}

    def _key(p):
        m = __import__("re").match(r"([A-Z]+)(\d+)$", p)
        return (order.get(p, 4), m.group(1) if m else p, int(m.group(2)) if m else 0)
    mcu_pins.sort(key=_key)
    color = {}
    k = 0
    for _, _, p in connections:
        if p in color:
            continue
        if p in WIRE:
            color[p] = WIRE[p]
        else:
            color[p] = SIG[k % len(SIG)]
            k += 1
    dest = {}
    for m, mp, p in connections:
        dest.setdefault(p, []).append(f"{m}.{mp}")
    row = 28
    mh = len(mcu_pins) * row + 52
    mod_h = [(len(p) * row + 46) for _, p in modules]
    W = 940
    H = max(mh, sum(mod_h) + 18 * (len(modules) - 1)) + 130
    mx, mw, my = 40, 170, 74
    out = [f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' width='{W}' "
           f"height='{H}' {FONT}>", f"<rect width='{W}' height='{H}' fill='#ffffff'/>",
           _t(W / 2, 34, title, 18, "middle", weight="600"),
           f"<rect x='{mx}' y='{my}' width='{mw}' height='{mh}' rx='10' fill='#0f766e'/>",
           _t(mx + mw / 2, my + 26, mcu, 14, "middle", "#ffffff", "600")]
    for i, p in enumerate(mcu_pins):
        y = my + 52 + i * row
        c = color[p]
        out.append(_t(mx + mw - 10, y + 4, p, 12.5, "end", "#ffffff", "700"))
        out.append(f"<line x1='{mx+mw}' y1='{y}' x2='{mx+mw+40}' y2='{y}' stroke='{c}' "
                   f"stroke-width='3'/>")
        label = ", ".join(dest[p]) if p not in WIRE else ("power rail" if p != "GND" else "common ground")
        tw = 7 * len(label) + 18
        out.append(f"<rect x='{mx+mw+40}' y='{y-10}' width='{tw}' height='20' rx='10' "
                   f"fill='{c}' fill-opacity='0.12' stroke='{c}'/>")
        out.append(_t(mx + mw + 49, y + 4, label, 11.5, "start", c, "600"))
    bx, bw = 640, 250
    y = my
    for (name, pins), h in zip(modules, mod_h):
        out.append(f"<rect x='{bx}' y='{y}' width='{bw}' height='{h}' rx='10' fill='#1e3a8a'/>")
        out.append(_t(bx + bw / 2, y + 26, name, 13.5, "middle", "#ffffff", "600"))
        for j, p in enumerate(pins):
            py = y + 52 + j * row
            net = next((mp for m, pp, mp in connections if m == name and pp == p), None)
            c = color.get(net, "#9ca3af")
            out.append(_t(bx + 12, py + 4, p, 12.5, "start", "#ffffff", "700"))
            out.append(f"<line x1='{bx-40}' y1='{py}' x2='{bx}' y2='{py}' stroke='{c}' "
                       f"stroke-width='3'/>")
            if net:
                tw = 8 * len(net) + 18
                out.append(f"<rect x='{bx-40-tw}' y='{py-10}' width='{tw}' height='20' rx='10' "
                           f"fill='{c}' fill-opacity='0.12' stroke='{c}'/>")
                out.append(_t(bx - 40 - tw / 2, py + 4, net, 11.5, "middle", c, "700"))
        y += h + 18
    out.append(_t(W / 2, H - 40, "Net-label style: pins with the same label are connected.",
                  11.5, "middle", "#374151"))
    out.append(_t(W / 2, H - 22, "Red = 5 V supply, orange = 3.3 V, black = GND, "
                  "other colours = signal nets", 11, "middle", "#6b7280"))
    out.append("</svg>")
    open(path, "w").write("\n".join(out))


# ------------------------------------------------------------- animated block flow
def flow(path, title, columns, accent="#2563eb", subtitle=""):
    """columns: list of lists of block labels (use '\\n' for line breaks).
    Draws left-to-right stages with animated data flowing along the arrows."""
    bw, bh, gx, gy = 150, 62, 62, 26
    n = len(columns)
    rows = max(len(c) for c in columns)
    W = 40 + n * bw + (n - 1) * gx + 40
    H = 90 + rows * bh + (rows - 1) * gy + 50
    top = 76
    pos = {}
    out = [f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' width='{W}' "
           f"height='{H}' {FONT}>",
           "<style>"
           ".flow{stroke-dasharray:6 8;animation:dash 1.1s linear infinite}"
           "@keyframes dash{to{stroke-dashoffset:-28}}"
           ".blk{animation:glow 3.6s ease-in-out infinite}"
           "@keyframes glow{0%,100%{opacity:.88}50%{opacity:1}}"
           ".dot{animation:move 2.2s linear infinite}"
           "</style>",
           f"<rect width='{W}' height='{H}' rx='14' fill='#0b1220'/>",
           _t(W / 2, 34, title, 18, "middle", "#f8fafc", "600")]
    if subtitle:
        out.append(_t(W / 2, 56, subtitle, 12, "middle", "#94a3b8"))
    for ci, col in enumerate(columns):
        x = 40 + ci * (bw + gx)
        total = len(col) * bh + (len(col) - 1) * gy
        y0 = top + (rows * bh + (rows - 1) * gy - total) / 2
        for ri, label in enumerate(col):
            y = y0 + ri * (bh + gy)
            pos[(ci, ri)] = (x, y)
            delay = ci * 0.6
            out.append(f"<g class='blk' style='animation-delay:{delay}s'>"
                       f"<rect x='{x}' y='{y:.1f}' width='{bw}' height='{bh}' rx='10' "
                       f"fill='#111c33' stroke='{accent}' stroke-width='2'/></g>")
            lines = label.split("\n")
            for li, ln in enumerate(lines):
                ly = y + bh / 2 + (li - (len(lines) - 1) / 2) * 15 + 4
                out.append(_t(x + bw / 2, ly, ln, 12.5, "middle", "#e2e8f0",
                              "600" if li == 0 else "400"))
    for ci in range(n - 1):
        for ri in range(len(columns[ci])):
            for rj in range(len(columns[ci + 1])):
                x1, y1 = pos[(ci, ri)]
                x2, y2 = pos[(ci + 1, rj)]
                a = (x1 + bw, y1 + bh / 2)
                b = (x2, y2 + bh / 2)
                mid = (a[0] + b[0]) / 2
                d = f"M{a[0]},{a[1]:.1f} C{mid},{a[1]:.1f} {mid},{b[1]:.1f} {b[0]-6},{b[1]:.1f}"
                out.append(f"<path d='{d}' fill='none' stroke='#334155' stroke-width='2'/>")
                out.append(f"<path class='flow' d='{d}' fill='none' stroke='{accent}' "
                           f"stroke-width='2.4' style='animation-delay:{ci*0.3}s'/>")
                out.append(f"<polygon points='{b[0]-8},{b[1]-5:.1f} {b[0]},{b[1]:.1f} "
                           f"{b[0]-8},{b[1]+5:.1f}' fill='{accent}'/>")
    out.append("</svg>")
    open(path, "w").write("\n".join(out))


# ------------------------------------------------------------ animated scope trace
def _wave(kind, t, **k):
    """t in cycles (0..1 per period). Returns -1..1."""
    p = (t - k.get("phase", 0.0)) % 1.0
    if kind == "square":
        return 1.0 if p < k.get("duty", 0.5) else -1.0
    if kind == "sine":
        return math.sin(2 * math.pi * p)
    if kind == "triangle":
        return 4 * p - 1 if p < 0.5 else 3 - 4 * p
    if kind == "rc555":  # capacitor voltage between 1/3 and 2/3 Vcc
        duty = k.get("duty", 0.6)
        if p < duty:
            x = p / duty
            return -1 + 2 * (1 - math.exp(-x * 1.6)) / (1 - math.exp(-1.6))
        x = (p - duty) / (1 - duty)
        return 1 - 2 * (1 - math.exp(-x * 1.6)) / (1 - math.exp(-1.6))
    if kind == "mono":  # monostable timing capacitor: charge, then instant discharge
        d = k.get("duty", 0.5)
        if p < d:
            x = p / d
            return -1 + 2 * (1 - math.exp(-x * 1.1)) / (1 - math.exp(-1.1))
        return -1.0
    if kind == "ecg":
        def g(c, w, a):
            return a * math.exp(-((p - c) / w) ** 2)
        return (g(0.18, 0.035, 0.18) - g(0.30, 0.010, 0.15) + g(0.32, 0.012, 1.0)
                - g(0.345, 0.012, 0.28) + g(0.55, 0.05, 0.32)) * 1.6 - 0.35
    if kind == "ppg":
        return (math.exp(-((p - 0.22) / 0.09) ** 2) * 1.0
                + math.exp(-((p - 0.48) / 0.10) ** 2) * 0.35) * 1.8 - 0.9
    if kind == "resp":
        return math.sin(2 * math.pi * p) * 0.9
    if kind == "emg":
        burst = 1.0 if 0.3 < p < 0.7 else 0.12
        return burst * math.sin(97 * p * math.pi) * math.sin(31 * p * math.pi) * 0.95
    if kind == "envelope":
        return 0.9 if 0.3 < p < 0.7 else -0.8
    if kind == "pulse":  # short pulses e.g. drops / monostable
        return 1.0 if p < k.get("duty", 0.12) else -1.0
    if kind == "ramp":
        return 2 * p - 1
    if kind == "step":
        levels = k.get("levels", [-0.8, -0.2, 0.4, 0.9, 0.2, -0.5])
        return levels[int(p * len(levels)) % len(levels)]
    if kind == "pwm":
        duty = 0.15 + 0.7 * (0.5 + 0.5 * math.sin(2 * math.pi * math.floor(t * 1) / 8))
        return 1.0 if (t * 8) % 1.0 < duty else -1.0
    return 0.0


def scope(path, title, traces, readouts=(), periods=3, period_s=3.0):
    """traces: list of dicts {kind, label, color, **params}. Each gets its own channel.
    readouts: list of (label, value) shown on the right panel."""
    W, chh = 880, 130
    H = 70 + chh * len(traces) + 30
    sx, sw = 30, 600
    out = [f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' width='{W}' "
           f"height='{H}' {FONT}>",
           "<style>.trace{animation:scroll %.1fs linear infinite}"
           "@keyframes scroll{from{transform:translateX(0)}to{transform:translateX(-%dpx)}}"
           ".blink{animation:bl 1s steps(2) infinite}@keyframes bl{50%%{opacity:.25}}"
           "</style>" % (period_s, sw),
           f"<rect width='{W}' height='{H}' rx='14' fill='#0b1220'/>",
           _t(sx, 36, title, 17, "start", "#f8fafc", "600"),
           f"<circle class='blink' cx='{W-40}' cy='31' r='6' fill='#22c55e'/>",
           _t(W - 54, 36, "LIVE", 12, "end", "#22c55e", "700")]
    for i, tr in enumerate(traces):
        y0 = 60 + i * chh
        cid = f"c{i}"
        out.append(f"<clipPath id='{cid}'><rect x='{sx}' y='{y0}' width='{sw}' "
                   f"height='{chh-14}'/></clipPath>")
        out.append(f"<rect x='{sx}' y='{y0}' width='{sw}' height='{chh-14}' fill='#04130b' "
                   f"stroke='#1f2937'/>")
        for gx in range(1, 10):
            out.append(f"<line x1='{sx+gx*sw/10}' y1='{y0}' x2='{sx+gx*sw/10}' "
                       f"y2='{y0+chh-14}' stroke='#0f2a1c'/>")
        for gy in range(1, 4):
            yy = y0 + gy * (chh - 14) / 4
            out.append(f"<line x1='{sx}' y1='{yy}' x2='{sx+sw}' y2='{yy}' stroke='#0f2a1c'/>")
        amp = (chh - 14) / 2 - 10
        mid = y0 + (chh - 14) / 2
        pts = []
        N = 900
        for j in range(N * 2 + 1):
            xx = sx + j * sw / N
            t = j / N * periods
            v = _wave(tr["kind"], t, **{k: v for k, v in tr.items()
                                        if k not in ("kind", "label", "color")})
            pts.append(f"{xx:.1f},{mid - v*amp:.1f}")
        color = tr.get("color", "#22c55e")
        out.append(f"<g clip-path='url(#{cid})'><polyline class='trace' points='"
                   f"{' '.join(pts)}' fill='none' stroke='{color}' stroke-width='2.2' "
                   f"stroke-linejoin='round'/></g>")
        out.append(_t(sx + 8, y0 + 16, f"CH{i+1}  {tr['label']}", 11.5, "start", color, "600"))
    px = sx + sw + 24
    out.append(f"<rect x='{px}' y='60' width='{W-px-30}' height='{chh*len(traces)-14}' "
               f"rx='10' fill='#111c33' stroke='#1e293b'/>")
    for k, (lab, val) in enumerate(readouts):
        yy = 92 + k * 46
        out.append(_t(px + 16, yy, lab, 11, "start", "#94a3b8"))
        out.append(_t(px + 16, yy + 22, val, 18, "start", "#f8fafc", "700"))
    out.append("</svg>")
    open(path, "w").write("\n".join(out))


# ---------------------------------------------------------------- schematic symbols
class Sch:
    """Minimal schematic canvas with standard symbols."""

    def __init__(self, W, H, title):
        self.W, self.H = W, H
        self.o = [f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' "
                  f"width='{W}' height='{H}' {FONT}>",
                  f"<rect width='{W}' height='{H}' fill='#ffffff'/>",
                  _t(W / 2, 30, title, 17, "middle", weight="600")]

    def line(self, *pts, c="#111827", w=2):
        d = "M" + " L".join(f"{x},{y}" for x, y in pts)
        self.o.append(f"<path d='{d}' fill='none' stroke='{c}' stroke-width='{w}'/>")

    def dot(self, x, y):
        self.o.append(f"<circle cx='{x}' cy='{y}' r='3.5' fill='#111827'/>")

    def text(self, x, y, s, size=12, anchor="start", fill="#111827", weight="400"):
        self.o.append(_t(x, y, s, size, anchor, fill, weight))

    def res(self, x, y, vertical, label, value=""):
        """Resistor of length 60 starting at (x,y)."""
        z = []
        for i in range(7):
            off = 0 if i in (0, 6) else (8 if i % 2 else -8)
            z.append((off, 10 + i * 6.67))
        if vertical:
            pts = [(x, y), (x, y + 10)] + [(x + a, y + b) for a, b in z] + [(x, y + 60)]
            self.line(*pts)
            self.text(x + 14, y + 28, label, 12, weight="600")
            self.text(x + 14, y + 43, value, 11, fill="#2563eb")
        else:
            pts = [(x, y), (x + 10, y)] + [(x + b, y + a) for a, b in z] + [(x + 60, y)]
            self.line(*pts)
            self.text(x + 30, y - 14, f"{label} {value}".strip(), 11.5, "middle")

    def cap(self, x, y, vertical, label, value="", polar=False):
        if vertical:
            self.line((x, y), (x, y + 25))
            self.line((x - 14, y + 25), (x + 14, y + 25), w=3)
            self.line((x - 14, y + 33), (x + 14, y + 33), w=3)
            self.line((x, y + 33), (x, y + 60))
            if polar:
                self.text(x - 22, y + 22, "+", 12)
            self.text(x + 18, y + 26, label, 12, weight="600")
            self.text(x + 18, y + 41, value, 11, fill="#2563eb")
        else:
            self.line((x, y), (x + 25, y))
            self.line((x + 25, y - 14), (x + 25, y + 14), w=3)
            self.line((x + 33, y - 14), (x + 33, y + 14), w=3)
            self.line((x + 33, y), (x + 60, y))
            self.text(x + 30, y - 20, f"{label} {value}".strip(), 11.5, "middle")

    def led(self, x, y, label="LED", color="#dc2626"):
        """Vertical LED, anode at top (x,y), length 60."""
        self.line((x, y), (x, y + 20))
        self.o.append(f"<polygon points='{x-12},{y+20} {x+12},{y+20} {x},{y+38}' "
                      f"fill='{color}' stroke='#111827' stroke-width='1.5'/>")
        self.line((x - 12, y + 38), (x + 12, y + 38))
        self.line((x, y + 38), (x, y + 60))
        for k in (0, 8):
            self.line((x + 14, y + 22 + k), (x + 24, y + 14 + k), c=color, w=1.6)
        self.text(x + 28, y + 36, label, 12, weight="600")

    def diode(self, x, y, label, vertical=True):
        if vertical:  # anode top
            self.line((x, y), (x, y + 20))
            self.o.append(f"<polygon points='{x-11},{y+20} {x+11},{y+20} {x},{y+38}' "
                          f"fill='#ffffff' stroke='#111827' stroke-width='2'/>")
            self.line((x - 11, y + 38), (x + 11, y + 38))
            self.line((x, y + 38), (x, y + 60))
            self.text(x + 16, y + 34, label, 12, weight="600")
        else:  # anode left
            self.line((x, y), (x + 20, y))
            self.o.append(f"<polygon points='{x+20},{y-11} {x+20},{y+11} {x+38},{y}' "
                          f"fill='#ffffff' stroke='#111827' stroke-width='2'/>")
            self.line((x + 38, y - 11), (x + 38, y + 11))
            self.line((x + 38, y), (x + 60, y))
            self.text(x + 30, y - 16, label, 12, "middle", weight="600")

    def gnd(self, x, y):
        self.line((x, y), (x, y + 10))
        for i, w in enumerate((14, 9, 4)):
            self.line((x - w, y + 10 + i * 5), (x + w, y + 10 + i * 5))

    def vcc(self, x, y, label="+VCC"):
        self.line((x, y), (x, y - 12))
        self.line((x - 10, y - 12), (x + 10, y - 12), w=2.5)
        self.text(x, y - 18, label, 11.5, "middle", "#dc2626", "600")

    def ic(self, x, y, w, h, name, left, right, top=(), bottom=()):
        """Box with pins. left/right: list of (pin_no, name). Returns pin coords."""
        self.o.append(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='6' "
                      f"fill='#f1f5f9' stroke='#111827' stroke-width='2'/>")
        self.text(x + w / 2, y + h / 2 + 5, name, 14, "middle", weight="700")
        pins = {}
        for i, (n, s) in enumerate(left):
            py = y + (i + 1) * h / (len(left) + 1)
            self.line((x - 22, py), (x, py))
            self.text(x + 6, py + 4, s, 10.5)
            self.text(x - 6, py - 5, str(n), 9.5, "end", "#6b7280")
            pins[n] = (x - 22, py)
        for i, (n, s) in enumerate(right):
            py = y + (i + 1) * h / (len(right) + 1)
            self.line((x + w, py), (x + w + 22, py))
            self.text(x + w - 6, py + 4, s, 10.5, "end")
            self.text(x + w + 6, py - 5, str(n), 9.5, "start", "#6b7280")
            pins[n] = (x + w + 22, py)
        for i, (n, s) in enumerate(top):
            px = x + (i + 1) * w / (len(top) + 1)
            self.line((px, y - 22), (px, y))
            self.text(px, y + 14, s, 10.5, "middle")
            self.text(px + 4, y - 8, str(n), 9.5, "start", "#6b7280")
            pins[n] = (px, y - 22)
        for i, (n, s) in enumerate(bottom):
            px = x + (i + 1) * w / (len(bottom) + 1)
            self.line((px, y + h), (px, y + h + 22))
            self.text(px, y + h - 6, s, 10.5, "middle")
            self.text(px + 4, y + h + 16, str(n), 9.5, "start", "#6b7280")
            pins[n] = (px, y + h + 22)
        return pins

    def note(self, x, y, lines, size=11.5):
        for i, s in enumerate(lines):
            self.text(x, y + i * 17, s, size, fill="#374151")

    def save(self, path):
        self.o.append("</svg>")
        open(path, "w").write("\n".join(self.o))
