"""Generate xpeel.edl (EDM screen) for the XPeel support module."""
import sys

# Colour indices from the standard EDM colors.list used at DLS
BG, BLACK, BTN, CTL_FG, CTL_BG, MON_FG, MON_BG = 3, 14, 4, 25, 5, 16, 10
GREEN, DKGREEN, RED = 15, 19, 20

FONT = "arial-medium-r-12.0"
BOLD = "arial-bold-r-12.0"
objs = []


def geom(x, y, w, h):
    return f"x {x}\ny {y}\nw {w}\nh {h}\n"


def rect(x, y, w, h, fill=None):
    body = f"lineColor index {BLACK}\n"
    if fill is not None:
        body += f"fill\nfillColor index {fill}\n"
    objs.append(("activeRectangleClass", "4 0 0", "Rectangle", geom(x, y, w, h) + body))


def text(x, y, w, h, s, font=FONT, align="left", opaque=False):
    objs.append(("activeXTextClass", "4 1 1", "Static Text",
                 geom(x, y, w, h)
                 + f'font "{font}"\nfontAlign "{align}"\nfgColor index {BLACK}\n'
                 f'bgColor index {BG}\n' + ("" if opaque else "useDisplayBg\n")
                 + f'value {{\n  "{s}"\n}}\n'))


def monitor(x, y, w, h, pv, units=False, alarm=True, align="left"):
    body = (f'controlPv "{pv}"\nformat "default"\nfont "{FONT}"\nfontAlign "{align}"\n'
            f"fgColor index {MON_FG}\n" + ("fgAlarm\n" if alarm else "")
            + f"bgColor index {MON_BG}\nlimitsFromDb\nnullColor index 40\n"
            "useHexPrefix\n" + ("showUnits\n" if units else "")
            + 'newPos\nobjType "monitors"\n')
    objs.append(("activeXTextDscClass:noedit", "4 7 0", "Text Monitor", geom(x, y, w, h) + body))


def entry(x, y, w, h, pv):
    body = (f'controlPv "{pv}"\nformat "decimal"\nfont "{FONT}"\nfontAlign "left"\n'
            f"fgColor index {CTL_FG}\nbgColor index {CTL_BG}\neditable\nmotifWidget\n"
            "limitsFromDb\nnullColor index 40\nsmartRefresh\nuseHexPrefix\n"
            'newPos\nobjType "controls"\n')
    objs.append(("activeXTextDscClass", "4 7 0", "Text Control", geom(x, y, w, h) + body))


def button(x, y, w, h, pv, label, font=BOLD, vis_pv=None):
    body = (f"fgColor index {BLACK}\nonColor index {BTN}\noffColor index {BTN}\n"
            f"topShadowColor index 1\nbotShadowColor index 11\n"
            f'controlPv "{pv}"\npressValue "1"\nonLabel "{label}"\noffLabel "{label}"\n'
            f'3d\nfont "{font}"\n')
    if vis_pv:  # only show when vis_pv is 0 (i.e. not busy)
        body += f'visPv "{vis_pv}"\nvisMin "0"\nvisMax "1"\n'
    objs.append(("activeMessageButtonClass", "4 0 0", "Message Button", geom(x, y, w, h) + body))


def menu(x, y, w, h, pv):
    body = (f"fgColor index {CTL_FG}\nbgColor index {BTN}\ninconsistentColor index 0\n"
            f"topShadowColor index 1\nbotShadowColor index 11\n"
            f'controlPv "{pv}"\nindicatorPv "{pv}"\nfont "{FONT}"\n')
    objs.append(("activeMenuButtonClass", "4 0 0", "Menu Button", geom(x, y, w, h) + body))


def led(x, y, pv, on=GREEN, off=DKGREEN, size=16):
    body = (f'controlPv "{pv}"\nlineColor index {BLACK}\nonColor index {on}\n'
            f"offColor index {off}\nlineWidth 1\nnumBits 1\n")
    objs.append(("ByteClass", "4 0 0", "Byte", geom(x, y, size, size) + body))


def group(x, y, w, h, title):
    rect(x, y, w, h)
    text(x + 8, y - 8, len(title) * 8 + 8, 16, title, font=BOLD, opaque=True)


# ----------------------------------------------------------------- layout
W, H = 610, 505
P = "$(P)"
L, R, CW = 10, 315, 285   # left/right column x, column width
ROW = 24

# Title bar
rect(0, 0, W, 34, fill=BTN)
text(10, 7, 300, 20, "Azenta Plate Seal Remover", font="arial-bold-r-16.0")
text(W - 210, 9, 200, 18, P, align="right")

# --- Status ---------------------------------------------------------------
gx, gy, gh = L, 52, 200
group(gx, gy, CW, gh, "Status")
y = gy + 14
text(gx + 10, y, 80, 18, "Comms");   led(gx + 95, y + 1, P + "STAT:POLL.SEVR", on=RED, off=GREEN)
monitor(gx + 120, y, 155, 18, P + "STAT:POLL.STAT", alarm=False)
y += ROW
text(gx + 10, y, 80, 18, "Busy");    led(gx + 95, y + 1, P + "BUSY")
y += ROW
text(gx + 10, y, 80, 18, "Fault");   led(gx + 95, y + 1, P + "FAULT", on=RED)
y += ROW
text(gx + 10, y, 80, 18, "Firmware"); monitor(gx + 95, y, 180, 18, P + "VERSION", alarm=False)
for i in (1, 2, 3):
    y += ROW
    text(gx + 10, y, 80, 18, f"Error {i}")
    monitor(gx + 95, y, 180, 18, f"{P}ERR{i}:MSG")

# --- Tape -----------------------------------------------------------------
gx, gy, gh = L, 268, 100
group(gx, gy, CW, gh, "Tape")
y = gy + 14
text(gx + 10, y, 120, 18, "Supply left");   monitor(gx + 135, y, 140, 18, P + "TAPE:SUPPLY", units=True)
y += ROW
text(gx + 10, y, 120, 18, "Take-up room");  monitor(gx + 135, y, 140, 18, P + "TAPE:TAKEUP", units=True)
y += ROW
text(gx + 10, y, 120, 18, "Low tape");      led(gx + 135, y + 1, P + "TAPE:WARN", on=RED)

# --- Settings -------------------------------------------------------------
gx, gy, gh = L, 384, 112
group(gx, gy, CW, gh, "Settings")
y = gy + 14
text(gx + 10, y, 120, 18, "Plate check");      menu(gx + 135, y - 1, 140, 20, P + "PLATECHECK")
y += ROW
text(gx + 10, y, 120, 18, "Seal threshold");   monitor(gx + 135, y, 140, 18, P + "SEAL:THRESHOLD_RBV")
y += ROW
text(gx + 10, y, 120, 18, "Set (seal if >)");  entry(gx + 135, y, 140, 18, P + "SEAL:THRESHOLD_HIGHER")
y += ROW
text(gx + 10, y, 120, 18, "Set (seal if <)");  entry(gx + 135, y, 140, 18, P + "SEAL:THRESHOLD_LOWER")

# --- Peel -----------------------------------------------------------------
gx, gy, gh = R, 52, 200
group(gx, gy, CW, gh, "Peel")
y = gy + 14
text(gx + 10, y, 100, 18, "Parameter set"); menu(gx + 120, y - 1, 155, 20, P + "PEEL:SET")
y += ROW + 2
text(gx + 10, y, 100, 18, "Adhere time");   menu(gx + 120, y - 1, 155, 20, P + "PEEL:ADHERE")
y += ROW + 8
# drawn first, so it only shows while the button is hidden (BUSY=1)
text(gx + 10, y + 11, 265, 18, "Busy...", font=BOLD, align="center")
button(gx + 10, y, 265, 40, P + "PEEL", "PEEL", font="arial-bold-r-16.0", vis_pv=P + "BUSY")
y += 52
button(gx + 10, y, 130, 26, P + "SEALCHECK", "Seal check", vis_pv=P + "BUSY")
text(gx + 150, y + 4, 95, 18, "Seal present")
led(gx + 252, y + 5, P + "SEAL:PRESENT", on=RED)

# --- Motion / maintenance -------------------------------------------------
gx, gy, gh = R, 268, 228
group(gx, gy, CW, gh, "Motion / maintenance")
bw, bh = 128, 26
c1, c2 = gx + 10, gx + 147
y = gy + 16
button(c1, y, bw, bh, P + "CONVEYOR:IN", "Conveyor in", font=FONT, vis_pv=P + "BUSY")
button(c2, y, bw, bh, P + "CONVEYOR:OUT", "Conveyor out", font=FONT, vis_pv=P + "BUSY")
y += 34
button(c1, y, bw, bh, P + "ELEVATOR:UP", "Elevator up", font=FONT, vis_pv=P + "BUSY")
button(c2, y, bw, bh, P + "ELEVATOR:DOWN", "Elevator down", font=FONT, vis_pv=P + "BUSY")
y += 34
button(c1, y, bw, bh, P + "SPOOL:ADVANCE", "Advance tape", font=FONT, vis_pv=P + "BUSY")
y += 46
button(c1, y, bw, bh, P + "RESET", "Reset", vis_pv=P + "BUSY")
text(c2, y + 5, bw, 18, "Home + fresh tape")
y += 34
button(c1, y, bw, bh, P + "RESTART", "Restart unit")
text(c2, y + 5, bw, 18, "Power-cycles peeler")

# ----------------------------------------------------------------- output
out = [
    "4 0 1",
    "beginScreenProperties",
    "major 4", "minor 0", "release 1",
    "x 100", "y 100", f"w {W}", f"h {H}",
    f'font "{FONT}"', f'ctlFont "{FONT}"', f'btnFont "{FONT}"',
    f"fgColor index {BLACK}", f"bgColor index {BG}", f"textColor index {BLACK}",
    f"ctlFgColor1 index {CTL_FG}", "ctlFgColor2 index 30",
    f"ctlBgColor1 index {CTL_BG}", "ctlBgColor2 index 3",
    "topShadowColor index 1", "botShadowColor index 11",
    'title "XPeel - $(P)"',
    "showGrid", "snapToGrid", "gridSize 4",
    "endScreenProperties",
    "",
]
for cls, ver, label, body in objs:
    major, minor, release = ver.split()
    out += [f"# ({label})", f"object {cls}", "beginObjectProperties",
            f"major {major}", f"minor {minor}", f"release {release}"]
    out += body.rstrip("\n").split("\n")
    out += ["endObjectProperties", ""]

open(sys.argv[1], "w").write("\n".join(out))
print(f"{len(objs)} objects written to {sys.argv[1]}")
