#!/usr/bin/env python3
"""AgentQuest Badge entry — compose one 1024x1024 image. PURE STDLIB.

The entry image is built from the REAL AgentQuest profile screenshot of
gemsen.ai (read live from BNB Smart Chain on 5 Dec 2026: badge #1556
"Agent ID Holder", Day Streak 1, total check-ins 1, wallet 0x4d40...F86b,
handle gemsen.ai, Reputation 153 Bronze) plus one line about the first
check-in, written into the picture.

Why pure stdlib: the grader runs stock python:3.13-slim
(`python3 -P -s /bot/main.py`) — no Pillow, no fonts on the box. So this
program decodes the screenshot PNG with zlib + its own unfiltering, pastes
native-resolution crops onto a bytearray canvas, renders text with a
1-bit bitmap font shipped beside it (assets/font.json, generated at build
time from DejaVuSans-Bold), and encodes the result as PNG with zlib.
No third-party import, no network, no file read outside this repository.

Layout ("Day-1 Receipt", 1024x1024, all crops at native 1:1 scale):
  - top:    hero slice of the real screenshot (avatar, name Gemsen,
            @gemsen.ai, Verified pills, Reputation 153 / Badges 1 /
            Day Streak 1, Bronze level bar, Wallet 0x4d40...F86b)
  - then:   badge card #1556 (with its artwork) beside the Quest History
            rows (Current streak 1 day, Total check-ins 1, ...)
  - bottom: bright "receipt" panel with the first-check-in line in big
            black bitmap type, the full wallet address, and a stamp line.

Nothing is drawn from imagination: every profile pixel comes from the
screenshot file shipped beside this program. The only text this program
adds is the sentence, the full wallet address (the same address the
screenshot shows shortened) and the stamp line (facts from the chain).

Deterministic: fixed crops, fixed font data, no randomness, no dict/set
iteration order dependence, zlib at a fixed level.
Output: /output/entry.png (PNG, 1024x1024, <= 1 MiB).

Run: python3 main.py
"""

import json
import os
import struct
import sys
import zlib
from pathlib import Path

# ---------------------------------------------------------------- constants
W, H = 1024, 1024
MAX_BYTES = 1_048_576

BASE = Path(__file__).resolve().parent
SHOT = BASE / "assets" / "screenshot-aq-real.png"
FONT_JSON = BASE / "assets" / "font.json"

DARK = bytes((11, 14, 17))       # canvas / gaps — near-black navy
GOLD = bytes((240, 185, 11))     # BNB gold hairlines
CREAM = bytes((244, 239, 230))   # receipt panel
INK = bytes((17, 17, 17))        # sentence text on cream
MUTED = bytes((90, 80, 60))      # stamp text on cream
PANEL_LINE = bytes((200, 190, 170))

SENTENCE = (
    "Everyone hides Streak 1 until it hits 30. Not gemsen.ai \u2014 "
    "here is my Dec 4 receipt: Badge #1556, Bronze 153, check-in #1, "
    "zero shortcuts."
)
WALLET_FULL = "0x4d40A0672E71A3F1b8486bDb2F58CdC2e9A2F86b"
STAMP = "DAY 01 // DEC 4, 2026 // BADGE #1556 // STREAK 1 // BRONZE 153"

# Screenshot crops (x0, y0, x1, y1) measured on the 1100x4814 screenshot.
# S1: avatar + name + handle + pills + 153/1/1 stats + Bronze level +
#     wallet row (headerBox region; starts at the box top so the
#     "Public Profile" pill is whole; ends just after the wallet row).
CROP_HERO = (180, 335, 920, 853)
# S2: badge card #1556 with artwork (badgesBox region).
CROP_BADGE = (203, 2705, 368, 2947)
# S3: quest history rows incl. title, through "Quest Sparks held".
# x1 = 920 (full box width) so right-aligned values keep breathing room.
CROP_QUESTS = (203, 3005, 920, 3190)

GAP = 4          # gold hairline height between sections
BADGE_QUEST_GAP = 24


# ---------------------------------------------------------------- PNG decode
def read_png(path):
    """Return (width, height, raw_scanlines) for an 8-bit RGB PNG."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError("not a PNG file")
    pos = 8
    idat = bytearray()
    width = height = None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        typ = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if typ == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(
                ">IIBBBBB", chunk[:13])
            if depth != 8 or ctype != 2 or interlace != 0:
                raise RuntimeError(
                    f"unsupported PNG: depth={depth} ctype={ctype} "
                    f"interlace={interlace}")
        elif typ == b"IDAT":
            idat += chunk
        elif typ == b"IEND":
            break
        pos += 12 + length
    if width is None:
        raise RuntimeError("no IHDR found")
    raw = zlib.decompress(bytes(idat))
    if len(raw) != (width * 3 + 1) * height:
        raise RuntimeError("IDAT length mismatch")
    return width, height, raw


def unfilter_rows(width, height, raw, keep_until):
    """Unfilter scanlines 0..keep_until; return {row: rgb bytes} for the
    rows the caller needs (kept rows are named in KEEP_ROWS). Rows after
    keep_until are never decoded: nothing below them is used."""
    stride = width * 3 + 1
    row_bytes = width * 3
    mask7 = int.from_bytes(b"\x7f" * row_bytes, "big")
    mask1 = int.from_bytes(b"\x01" * row_bytes, "big")
    prev = bytes(row_bytes)
    kept = {}
    for i in range(keep_until + 1):
        f = raw[i * stride]
        row = raw[i * stride + 1:(i + 1) * stride]
        if f == 0:
            cur = row
        elif f == 2:  # Up: byte-wise add, big-int SWAR (no cross-byte carry)
            x = int.from_bytes(row, "big")
            p = int.from_bytes(prev, "big")
            low = (x & mask7) + (p & mask7)
            hi = ((x >> 7) & mask1) ^ ((p >> 7) & mask1) ^ ((low >> 7) & mask1)
            cur = ((low & mask7) | (hi << 7)).to_bytes(row_bytes, "big")
        elif f == 1:  # Sub
            cur = bytearray(row)
            for j in range(3, row_bytes):
                cur[j] = (cur[j] + cur[j - 3]) & 0xFF
            cur = bytes(cur)
        elif f == 3:  # Average
            cur = bytearray(row)
            for j in range(row_bytes):
                left = cur[j - 3] if j >= 3 else 0
                cur[j] = (cur[j] + ((left + prev[j]) >> 1)) & 0xFF
            cur = bytes(cur)
        elif f == 4:  # Paeth
            cur = bytearray(row)
            for j in range(row_bytes):
                a = cur[j - 3] if j >= 3 else 0
                b = prev[j]
                c = prev[j - 3] if j >= 3 else 0
                p = a + b - c
                pa = p - a if p >= a else a - p
                pb = p - b if p >= b else b - p
                pc = p - c if p >= c else c - p
                if pa <= pb and pa <= pc:
                    pr = a
                elif pb <= pc:
                    pr = b
                else:
                    pr = c
                cur[j] = (cur[j] + pr) & 0xFF
            cur = bytes(cur)
        else:
            raise RuntimeError(f"unknown PNG filter {f} at row {i}")
        if i in KEEP_ROWS:
            kept[i] = cur
        prev = cur
    return kept


KEEP_ROWS = frozenset(
    list(range(CROP_HERO[1], CROP_HERO[3]))
    + list(range(CROP_BADGE[1], CROP_BADGE[3]))
    + list(range(CROP_QUESTS[1], CROP_QUESTS[3]))
)


# ---------------------------------------------------------------- bitmap font
class BitmapFont:
    """1-bit bitmap font from assets/font.json (see gen-font.py)."""

    def __init__(self, path):
        data = json.loads(path.read_text())
        self.cell_h = data["cell_h"]
        self.glyphs = data["glyphs"]
        self.fallback = self.glyphs["?"]

    def glyph(self, ch):
        return self.glyphs.get(ch, self.fallback)

    def text_width(self, text, scale):
        return sum(self.glyph(ch)["adv"] for ch in text) * scale

    def wrap(self, text, scale, max_w):
        """Greedy word wrap; returns a list of lines that fit max_w."""
        words = text.split(" ")
        lines, cur = [], ""
        for word in words:
            if self.text_width(word, scale) > max_w:
                raise RuntimeError(f"word {word!r} exceeds panel width")
            trial = (cur + " " + word).strip()
            if self.text_width(trial, scale) <= max_w:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


def blit_text(canvas, font, x0, top, text, scale, color):
    """Draw one line of bitmap text onto the RGB bytearray canvas.

    top is the y of the ascender line; each glyph's ink rows sit at
    top + glyph_top * scale. Transparent glyph pixels leave the canvas
    untouched (the segment is read from the canvas, inked, written back).
    Returns the line's pixel width."""
    pen = x0
    for ch in text:
        g = font.glyph(ch)
        rows = g["rows"]
        if rows:
            gw = g["w"]
            left = g.get("left", 0)
            gy0 = top + g["top"] * scale
            span = gw * scale * 3
            for ri, bits in enumerate(rows):
                y = gy0 + ri * scale
                off = (y * W + pen + left * scale) * 3
                seg = bytearray(canvas[off:off + span])
                for k in range(gw):
                    if (bits >> (gw - 1 - k)) & 1:
                        s0 = k * scale * 3
                        seg[s0:s0 + scale * 3] = color * scale
                for s in range(scale):
                    o2 = ((y + s) * W + pen + left * scale) * 3
                    canvas[o2:o2 + span] = seg
        pen += g["adv"] * scale
    return pen - x0


# ---------------------------------------------------------------- PNG encode
def write_png(path, canvas):
    """Encode the RGB bytearray canvas as a PNG (filter 0, zlib level 6)."""
    stride = W * 3
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += canvas[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(typ, payload):
        out = struct.pack(">I", len(payload)) + typ + payload
        return out + struct.pack(">I", zlib.crc32(typ + payload) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    path.write_bytes(data)


# ---------------------------------------------------------------- compose
def compose():
    sw, sh, raw = read_png(SHOT)
    if (sw, sh) != (1100, 4814):
        raise RuntimeError(f"unexpected screenshot size {sw}x{sh}")
    max_row = max(CROP_HERO[3], CROP_BADGE[3], CROP_QUESTS[3]) - 1
    rows = unfilter_rows(sw, sh, raw, max_row)
    font = BitmapFont(FONT_JSON)

    canvas = bytearray(DARK * (W * H))

    def fill_rect(x0, y0, x1, y1, color):
        seg = color * (x1 - x0)
        for y in range(y0, y1):
            off = (y * W + x0) * 3
            canvas[off:off + len(seg)] = seg

    def paste_crop(crop, dx, dy):
        x0, y0, x1, y1 = crop
        wpx = x1 - x0
        for r in range(y0, y1):
            src = rows[r][x0 * 3:x1 * 3]
            off = ((dy + r - y0) * W + dx) * 3
            canvas[off:off + len(src)] = src
        return wpx, y1 - y0

    # --- row 1: hero slice, centred --------------------------------
    hw, hh = CROP_HERO[2] - CROP_HERO[0], CROP_HERO[3] - CROP_HERO[1]
    hx = (W - hw) // 2
    paste_crop(CROP_HERO, hx, 0)
    y = hh
    fill_rect(0, y, W, y + GAP, GOLD)
    y += GAP

    # --- row 2: badge card + quest rows, centred --------------------
    bw, bh = CROP_BADGE[2] - CROP_BADGE[0], CROP_BADGE[3] - CROP_BADGE[1]
    qw, qh = CROP_QUESTS[2] - CROP_QUESTS[0], CROP_QUESTS[3] - CROP_QUESTS[1]
    row_w = bw + BADGE_QUEST_GAP + qw
    bx = (W - row_w) // 2
    qx = bx + bw + BADGE_QUEST_GAP
    paste_crop(CROP_BADGE, bx, y)
    paste_crop(CROP_QUESTS, qx, y + (bh - qh) // 2)
    y += bh
    fill_rect(0, y, W, y + GAP, GOLD)
    y += GAP

    # --- bottom: receipt panel --------------------------------------
    panel_top = y
    panel_h = H - panel_top
    fill_rect(0, panel_top, W, H, CREAM)

    pad = 48
    text_w = W - 2 * pad
    addr_h = font.cell_h * 2
    stamp_h = font.cell_h * 1
    fixed = 18 + 8 + 2 + 10 + addr_h + 8 + stamp_h + 16
    budget = panel_h - fixed
    # largest sentence scale (3, then 2) whose wrap fits 3 lines + budget
    chosen = None
    for scale in (3, 2):
        lines = font.wrap(SENTENCE, scale, text_w)
        if len(lines) <= 3 and len(lines) * font.cell_h * scale <= budget:
            chosen = (scale, lines)
            break
    if chosen is None:
        raise RuntimeError("sentence does not fit the panel at any scale")
    scale, lines = chosen
    line_h = font.cell_h * scale

    ty = panel_top + 18
    for line in lines:
        blit_text(canvas, font, pad, ty, line, scale, INK)
        ty += line_h
    ty += 8
    fill_rect(pad, ty, W - pad, ty + 2, PANEL_LINE)
    ty += 10
    # full wallet address, scale 2
    blit_text(canvas, font, pad, ty, WALLET_FULL, 2, INK)
    ty += addr_h + 8
    # stamp line, scale 1
    blit_text(canvas, font, pad, ty, STAMP, 1, MUTED)

    return canvas


def main():
    if len(SENTENCE) > 200:
        raise RuntimeError("sentence exceeds the 200-char cap")
    out = Path("/output/entry.png")
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        out_path = out
    except OSError:
        out_path = Path.cwd() / "output" / "entry.png"
        out_path.parent.mkdir(parents=True, exist_ok=True)

    canvas = compose()
    write_png(out_path, canvas)
    os.chmod(out_path, 0o644)

    size = out_path.stat().st_size
    print(f"wrote {out_path} {W}x{H} {size} bytes "
          f"({size / 1024:.1f} KiB, cap {MAX_BYTES})")
    print(f"sentence: {len(SENTENCE)} chars (cap 200)")
    if size > MAX_BYTES:
        print("ERROR: over 1 MiB cap", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
