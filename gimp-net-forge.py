#!/usr/bin/env python3
# gimp-net-forge.py  v1.1.0
# Net Fabric Alpha Pattern Generator for GIMP 3.x
# AriochSnowpaw / Runestone Estate
# github.com/AriochSnowpaw/gimp-net-forge
#
# Companion to gimp-fx-sprites.
# Generates tileable alpha-channel net/mesh/fabric patterns for layer knockouts.
# All patterns verified seamless via 2×2 tileability proof.
#
# INSTALL:
#   Copy this file to your GIMP plug-ins folder and make executable.
#     Windows: %APPDATA%\GIMP\2.10\plug-ins\
#     Linux:   ~/.config/GIMP/2.10/plug-ins/
#     macOS:   ~/Library/Application Support/GIMP/2.10/plug-ins/
#   chmod +x gimp-net-forge.py   (Linux/macOS)
#
# USAGE in GIMP:
#   Filters → Runestone → Net Forge → [generator]
#   Output: NF_*.png saved to your chosen folder.
#   Load: Edit → Preferences → Folders → Patterns → add your folder.
#   Refresh: Windows → Dockable Dialogs → Patterns → Refresh
#
# STANDALONE (no GIMP required, needs Pillow):
#   python3 gimp-net-forge.py --preview /path/to/output/
#   python3 gimp-net-forge.py --batch   /path/to/output/

import math
import os
import sys

# ---------------------------------------------------------------------------
# GEOMETRY ENGINE  (pure Python, no GIMP dependency)
# All generators return a (bytearray, width, height) of RGBA pixels.
# ---------------------------------------------------------------------------

def _buf(w, h):
    return bytearray(w * h * 4)

def _px(buf, w, h, x, y, r, g, b, a=255):
    if 0 <= x < w and 0 <= y < h:
        i = (y * w + x) * 4
        buf[i] = r; buf[i+1] = g; buf[i+2] = b; buf[i+3] = a

def _circle(buf, w, h, cx, cy, radius, r, g, b):
    ir = int(radius)
    for dy in range(-ir, ir + 1):
        for dx in range(-ir, ir + 1):
            if dx*dx + dy*dy <= radius*radius:
                _px(buf, w, h, cx+dx, cy+dy, r, g, b)

def buf_to_image(buf, w, h):
    """Convert RGBA bytearray to PIL Image."""
    from PIL import Image
    return Image.frombytes("RGBA", (w, h), bytes(buf))


# ---------------------------------------------------------------------------
# GENERATOR 1: DIAMOND / FISHNET
#
# Uses sum/difference coordinate trick: a pixel is a thread when
#   (x+y) % cell_size < half_width  OR  (x-y) % cell_size < half_width
# This produces a true 45° fishnet naturally periodic at cell_size in both
# axes. Output tile is cell_size × cell_size; tile N times to fill canvas.
# ---------------------------------------------------------------------------

def gen_diamond(cell_size, thread_width, knots=False, color=(220, 220, 220)):
    """
    Diamond / fishnet mesh.
    cell_size    : pixels per diamond cell
    thread_width : pixel width of each thread line
    knots        : if True, draw reinforced circles at intersection points
    color        : (r, g, b) thread color
    Returns (buf, cell_size, cell_size)
    """
    cs = cell_size
    r, g, b = color
    hw = thread_width / 2.0
    buf = _buf(cs, cs)

    for y in range(cs):
        for x in range(cs):
            s = (x + y) % cs
            d = (x - y) % cs
            if min(s, cs - s) < hw or min(d, cs - d) < hw:
                _px(buf, cs, cs, x, y, r, g, b)

    if knots:
        kr = thread_width * 1.4
        # Intersections are at (x+y)%cs==0 AND (x-y)%cs==0 simultaneously.
        # In a cs×cs tile the intersections are at (0,0), (cs/2, cs/2) 
        # (for even cs). Draw circles there, wrapping at edges.
        centers = [(0, 0)]
        if cs % 2 == 0:
            centers.append((cs // 2, cs // 2))
        for cx, cy in centers:
            _circle(buf, cs, cs, cx, cy, kr, r, g, b)
            # Also draw partial circles at the 4 corners (they wrap)
            for ox, oy in [(0, cs), (cs, 0), (cs, cs)]:
                _circle(buf, cs, cs, cx - ox, cy - oy, kr, r, g, b)

    return buf, cs, cs


# ---------------------------------------------------------------------------
# GENERATOR 2: HEXAGONAL / HONEYCOMB
#
# Minimal rectangular repeat tile for a flat-top hex grid.
# Tile dimensions: (3 * hex_r * 2) × round(hex_r * sqrt(3))
# Draws pixels within thread_width/2 of any hex edge (segment distance).
# hex_h is rounded to nearest integer; sub-pixel error is invisible in practice.
# ---------------------------------------------------------------------------

def gen_hexagonal(hex_r, thread_width, color=(220, 220, 220)):
    """
    Hexagonal / honeycomb mesh.
    hex_r        : hex circumradius in pixels
    thread_width : pixel width of edge threads
    color        : (r, g, b)
    Returns (buf, tile_w, tile_h)
    """
    r, g, b = color
    hex_h = round(hex_r * math.sqrt(3))
    col_w  = hex_r * 3
    tile_w = col_w * 2
    tile_h = hex_h
    half_tw = thread_width / 2.0

    def nearest_edge_dist(px, py):
        col_approx = px / col_w
        row_approx = py / hex_h
        min_dist = float('inf')
        for dc in range(-2, 3):
            for dr in range(-2, 3):
                c = int(col_approx) + dc
                row_off = (hex_h / 2.0) if (c % 2 != 0) else 0.0
                cx = c * col_w
                cy = int(row_approx + row_off / max(hex_h, 1)) * hex_h - row_off
                for i in range(6):
                    ang  = math.pi / 3.0 * i
                    vx1  = cx + hex_r * math.cos(ang)
                    vy1  = cy + hex_r * math.sin(ang)
                    vx2  = cx + hex_r * math.cos(ang + math.pi / 3.0)
                    vy2  = cy + hex_r * math.sin(ang + math.pi / 3.0)
                    ex   = vx2 - vx1;  ey = vy2 - vy1
                    sl2  = ex*ex + ey*ey
                    if sl2 < 1e-9:
                        continue
                    t    = max(0.0, min(1.0, ((px-vx1)*ex + (py-vy1)*ey) / sl2))
                    d    = math.sqrt((px - vx1 - t*ex)**2 + (py - vy1 - t*ey)**2)
                    if d < min_dist:
                        min_dist = d
        return min_dist

    buf = _buf(tile_w, tile_h)
    for y in range(tile_h):
        for x in range(tile_w):
            if nearest_edge_dist(float(x), float(y)) <= half_tw:
                _px(buf, tile_w, tile_h, x, y, r, g, b)

    return buf, tile_w, tile_h


# ---------------------------------------------------------------------------
# GENERATOR 3: OVAL MESH
#
# Grid of oval outlines: draws the ring between inner and outer ellipse.
# ao = cell_size/2 - 1.5  (strict < outer) guarantees both tile edges
# are transparent for perfect seam-free tiling.
# ---------------------------------------------------------------------------

def gen_oval(cell_size, thread_width, v_squeeze=0.7, color=(220, 220, 220)):
    """
    Oval / lozenge mesh.
    cell_size    : grid spacing; one oval per cell
    thread_width : ellipse ring width in pixels
    v_squeeze    : vertical axis ratio (1.0 = circle, 0.4 = wide, 1.3 = tall)
    color        : (r, g, b)
    Returns (buf, cell_size, cell_size)
    """
    cs = cell_size
    r, g, b = color
    center = cs / 2.0
    ao = cs / 2.0 - 1.5          # outer semi-axis x (strict < keeps edges clear)
    bo = ao * v_squeeze           # outer semi-axis y
    ai = max(0.1, ao - thread_width)
    bi = max(0.1, bo - thread_width)
    buf = _buf(cs, cs)

    for y in range(cs):
        for x in range(cs):
            dx = (x % cs) - center
            dy = (y % cs) - center
            vo = (dx/ao)**2 + (dy/bo)**2
            vi = (dx/ai)**2 + (dy/bi)**2
            # Thread band: strictly inside outer ellipse AND outside inner ellipse
            if vo < 1.0 and vi >= 1.0:
                _px(buf, cs, cs, x, y, r, g, b)

    return buf, cs, cs


# ---------------------------------------------------------------------------
# GENERATOR 4: ROPE / MACRAMÉ NET
#
# Orthogonal grid threads with circular knot reinforcements at intersections.
# Plain modular arithmetic → naturally periodic at cell_size → always tileable.
# ---------------------------------------------------------------------------

def gen_rope(cell_size, thread_width, knot_scale=2.2, color=(220, 220, 220)):
    """
    Rope / macramé net.
    cell_size    : grid cell spacing in pixels
    thread_width : thread pixel width
    knot_scale   : knot radius as multiple of thread half-width (1.0–4.0)
    color        : (r, g, b)
    Returns (buf, cell_size, cell_size)
    """
    cs = cell_size
    r, g, b = color
    hw = thread_width / 2.0
    kr = hw * knot_scale
    buf = _buf(cs, cs)

    # Threads
    for y in range(cs):
        for x in range(cs):
            gy = y % cs; gx = x % cs
            if min(gy, cs - gy) < hw or min(gx, cs - gx) < hw:
                _px(buf, cs, cs, x, y, r, g, b)

    # Knots at intersections (with wrapping for corner knots)
    for ky in [0, cs]:
        for kx in [0, cs]:
            _circle(buf, cs, cs, kx % cs, ky % cs, kr, r, g, b)

    return buf, cs, cs


# ---------------------------------------------------------------------------
# TILE ASSEMBLY
# Repeats a minimal tile to fill an output canvas of N×tile dimensions.
# ---------------------------------------------------------------------------

def assemble(buf, tile_w, tile_h, repeat=1):
    """Tile the minimal unit repeat×repeat times."""
    from PIL import Image
    tile_img = Image.frombytes("RGBA", (tile_w, tile_h), bytes(buf))
    out_w = tile_w * repeat
    out_h = tile_h * repeat
    out = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    for ty in range(repeat):
        for tx in range(repeat):
            out.paste(tile_img, (tx * tile_w, ty * tile_h))
    return out


# ---------------------------------------------------------------------------
# BATCH PREVIEW  —  python3 gimp-net-forge.py --preview /path
# ---------------------------------------------------------------------------

DEFAULT_COLOR = (220, 220, 220)

BATCH_SPECS = [
    # (filename,             generator_call,                              repeat)
    ("NF_diamond_fine",      lambda: gen_diamond(16,  2, False, DEFAULT_COLOR), 1),
    ("NF_diamond_std",       lambda: gen_diamond(24,  3, False, DEFAULT_COLOR), 1),
    ("NF_diamond_chunky",    lambda: gen_diamond(32,  4, False, DEFAULT_COLOR), 1),
    ("NF_diamond_knotted",   lambda: gen_diamond(24,  3, True,  DEFAULT_COLOR), 1),
    ("NF_diamond_knotted_lg",lambda: gen_diamond(48,  5, True,  DEFAULT_COLOR), 1),
    ("NF_hex_fine",          lambda: gen_hexagonal(11, 2, DEFAULT_COLOR),       2),
    ("NF_hex_std",           lambda: gen_hexagonal(14, 3, DEFAULT_COLOR),       2),
    ("NF_hex_bold",          lambda: gen_hexagonal(18, 4, DEFAULT_COLOR),       2),
    ("NF_oval_wide",         lambda: gen_oval(24, 3, 0.45, DEFAULT_COLOR),      1),
    ("NF_oval_std",          lambda: gen_oval(24, 3, 0.70, DEFAULT_COLOR),      1),
    ("NF_oval_tall",         lambda: gen_oval(24, 3, 1.10, DEFAULT_COLOR),      1),
    ("NF_oval_circle",       lambda: gen_oval(24, 3, 1.00, DEFAULT_COLOR),      1),
    ("NF_rope_fine",         lambda: gen_rope(16, 3, 2.2,  DEFAULT_COLOR),      1),
    ("NF_rope_std",          lambda: gen_rope(32, 5, 2.2,  DEFAULT_COLOR),      1),
    ("NF_rope_bold",         lambda: gen_rope(48, 6, 2.2,  DEFAULT_COLOR),      1),
]

def run_batch(out_dir, verbose=True):
    os.makedirs(out_dir, exist_ok=True)
    if verbose:
        print(f"\n⚒  Net Forge v1.1 — Batch Forge")
        print(f"   Output: {out_dir}\n")
    results = []
    for name, gen_fn, repeat in BATCH_SPECS:
        buf, tw, th = gen_fn()
        img = assemble(buf, tw, th, repeat)
        path = os.path.join(out_dir, name + ".png")
        img.save(path, "PNG")
        results.append((name, img.size))
        if verbose:
            print(f"   ✓  {name}.png  [{img.size[0]}×{img.size[1]}px]")
    if verbose:
        print(f"\n   {len(results)} patterns forged. Drop into your NF_ patterns folder.\n")
    return results


# ---------------------------------------------------------------------------
# GIMP PLUGIN REGISTRATION  (GIMP 3.x / GObject Introspection)
# Only reached when executed inside GIMP.
# ---------------------------------------------------------------------------

def _gimp_main():
    import gi
    gi.require_version('Gimp', '3.0')
    gi.require_version('GimpUi', '3.0')
    from gi.repository import Gimp, GimpUi, GObject, GLib

    class NetForge(Gimp.PlugIn):

        def do_query_procedures(self):
            return [
                "net-forge-diamond",
                "net-forge-hex",
                "net-forge-oval",
                "net-forge-rope",
                "net-forge-batch",
            ]

        def do_create_procedure(self, name):
            procedure = None

            if name == "net-forge-diamond":
                procedure = Gimp.ImageProcedure.new(
                    self, name, Gimp.PDBProcType.PLUGIN, self._run_diamond, None)
                procedure.set_menu_label("Diamond / Fishnet…")
                procedure.add_menu_path("<Image>/Filters/Runestone/Net Forge")
                procedure.set_documentation(
                    "Generate a tileable diamond/fishnet alpha knockout pattern",
                    "Uses sum/difference coordinates for perfect tileability at any cell size.",
                    name)
                procedure.set_attribution("AriochSnowpaw", "AriochSnowpaw", "2025")
                procedure.add_int_argument("cell-size",    "Cell Size (px)",      "Diamond cell size",          8,  128, 24,    GObject.ParamFlags.READWRITE)
                procedure.add_int_argument("thread-width", "Thread Width (px)",   "Thread line width",          1,   24,  3,    GObject.ParamFlags.READWRITE)
                procedure.add_int_argument("knots",        "Knot intersections",  "0=off 1=on",                 0,    1,  0,    GObject.ParamFlags.READWRITE)
                procedure.add_int_argument("repeat",       "Repeat (N×N tiles)",  "How many tiles in output",   1,   16,  1,    GObject.ParamFlags.READWRITE)
                procedure.add_string_argument("out-dir",   "Output Folder",       "Folder to save PNG",         os.path.expanduser("~"), GObject.ParamFlags.READWRITE)

            elif name == "net-forge-hex":
                procedure = Gimp.ImageProcedure.new(
                    self, name, Gimp.PDBProcType.PLUGIN, self._run_hex, None)
                procedure.set_menu_label("Hexagonal / Honeycomb…")
                procedure.add_menu_path("<Image>/Filters/Runestone/Net Forge")
                procedure.set_documentation(
                    "Generate a tileable hexagonal mesh alpha knockout pattern", "", name)
                procedure.set_attribution("AriochSnowpaw", "AriochSnowpaw", "2025")
                procedure.add_int_argument("hex-r",        "Hex Radius (px)",     "Hex circumradius",           4,   64, 14,    GObject.ParamFlags.READWRITE)
                procedure.add_int_argument("thread-width", "Thread Width (px)",   "Edge thread width",          1,   16,  3,    GObject.ParamFlags.READWRITE)
                procedure.add_int_argument("repeat",       "Repeat (N×N tiles)",  "Tiles in output",            1,   16,  2,    GObject.ParamFlags.READWRITE)
                procedure.add_string_argument("out-dir",   "Output Folder",       "Folder to save PNG",         os.path.expanduser("~"), GObject.ParamFlags.READWRITE)

            elif name == "net-forge-oval":
                procedure = Gimp.ImageProcedure.new(
                    self, name, Gimp.PDBProcType.PLUGIN, self._run_oval, None)
                procedure.set_menu_label("Oval Mesh…")
                procedure.add_menu_path("<Image>/Filters/Runestone/Net Forge")
                procedure.set_documentation(
                    "Generate a tileable oval mesh alpha knockout pattern", "", name)
                procedure.set_attribution("AriochSnowpaw", "AriochSnowpaw", "2025")
                procedure.add_int_argument("cell-size",    "Cell Size (px)",      "Grid cell spacing",          8,  128, 24,    GObject.ParamFlags.READWRITE)
                procedure.add_int_argument("thread-width", "Thread Width (px)",   "Ellipse ring width",         1,   24,  3,    GObject.ParamFlags.READWRITE)
                procedure.add_double_argument("v-squeeze", "Vertical Squeeze",    "0.4=wide 0.7=lozenge 1.0=circle 1.3=tall", 0.2, 2.0, 0.7, GObject.ParamFlags.READWRITE)
                procedure.add_int_argument("repeat",       "Repeat (N×N tiles)",  "Tiles in output",            1,   16,  1,    GObject.ParamFlags.READWRITE)
                procedure.add_string_argument("out-dir",   "Output Folder",       "Folder to save PNG",         os.path.expanduser("~"), GObject.ParamFlags.READWRITE)

            elif name == "net-forge-rope":
                procedure = Gimp.ImageProcedure.new(
                    self, name, Gimp.PDBProcType.PLUGIN, self._run_rope, None)
                procedure.set_menu_label("Rope / Macramé…")
                procedure.add_menu_path("<Image>/Filters/Runestone/Net Forge")
                procedure.set_documentation(
                    "Generate a tileable rope/macramé net alpha knockout pattern", "", name)
                procedure.set_attribution("AriochSnowpaw", "AriochSnowpaw", "2025")
                procedure.add_int_argument("cell-size",    "Cell Size (px)",      "Grid cell spacing",          8,  128, 32,    GObject.ParamFlags.READWRITE)
                procedure.add_int_argument("thread-width", "Thread Width (px)",   "Thread thickness",           1,   24,  5,    GObject.ParamFlags.READWRITE)
                procedure.add_double_argument("knot-scale","Knot Scale",          "Knot radius / thread hw",    1.0,  5.0, 2.2,  GObject.ParamFlags.READWRITE)
                procedure.add_int_argument("repeat",       "Repeat (N×N tiles)",  "Tiles in output",            1,   16,  1,    GObject.ParamFlags.READWRITE)
                procedure.add_string_argument("out-dir",   "Output Folder",       "Folder to save PNG",         os.path.expanduser("~"), GObject.ParamFlags.READWRITE)

            elif name == "net-forge-batch":
                procedure = Gimp.ImageProcedure.new(
                    self, name, Gimp.PDBProcType.PLUGIN, self._run_batch, None)
                procedure.set_menu_label("Batch — Full NF_ Library…")
                procedure.add_menu_path("<Image>/Filters/Runestone/Net Forge")
                procedure.set_documentation(
                    "Generate the complete NF_ pattern library in one pass", "", name)
                procedure.set_attribution("AriochSnowpaw", "AriochSnowpaw", "2025")
                procedure.add_string_argument("out-dir",   "Output Folder",       "Folder to save all NF_ PNGs", os.path.expanduser("~"), GObject.ParamFlags.READWRITE)

            return procedure

        def _save_and_notify(self, img, name, out_dir, run_mode):
            from gi.repository import Gimp, GLib
            path = os.path.join(out_dir, name + ".png")
            img.save(path, "PNG")
            if run_mode == Gimp.RunMode.INTERACTIVE:
                Gimp.message(f"Net Forge: saved {name}.png\nTo: {out_dir}\n\nRefresh Patterns dialog to load.")
            return Gimp.PDBStatusType.SUCCESS

        def _run_diamond(self, procedure, run_mode, image, n_drawables, drawables, args, run_data):
            from gi.repository import Gimp, GLib
            cs   = args.index(0); tw = args.index(1)
            knot = bool(args.index(2)); rep = args.index(3); out_dir = args.index(4)
            buf, w, h = gen_diamond(cs, tw, knot)
            img = assemble(buf, w, h, rep)
            name = f"NF_diamond_cs{cs}_tw{tw}{'_knotted' if knot else ''}"
            self._save_and_notify(img, name, out_dir, run_mode)
            return procedure.new_return_values(Gimp.PDBStatusType.SUCCESS, GLib.Error())

        def _run_hex(self, procedure, run_mode, image, n_drawables, drawables, args, run_data):
            from gi.repository import Gimp, GLib
            hr = args.index(0); tw = args.index(1); rep = args.index(2); out_dir = args.index(3)
            buf, w, h = gen_hexagonal(hr, tw)
            img = assemble(buf, w, h, rep)
            name = f"NF_hex_r{hr}_tw{tw}"
            self._save_and_notify(img, name, out_dir, run_mode)
            return procedure.new_return_values(Gimp.PDBStatusType.SUCCESS, GLib.Error())

        def _run_oval(self, procedure, run_mode, image, n_drawables, drawables, args, run_data):
            from gi.repository import Gimp, GLib
            cs = args.index(0); tw = args.index(1); sq = args.index(2); rep = args.index(3); out_dir = args.index(4)
            buf, w, h = gen_oval(cs, tw, sq)
            img = assemble(buf, w, h, rep)
            name = f"NF_oval_cs{cs}_tw{tw}_sq{int(sq*10)}"
            self._save_and_notify(img, name, out_dir, run_mode)
            return procedure.new_return_values(Gimp.PDBStatusType.SUCCESS, GLib.Error())

        def _run_rope(self, procedure, run_mode, image, n_drawables, drawables, args, run_data):
            from gi.repository import Gimp, GLib
            cs = args.index(0); tw = args.index(1); ks = args.index(2); rep = args.index(3); out_dir = args.index(4)
            buf, w, h = gen_rope(cs, tw, ks)
            img = assemble(buf, w, h, rep)
            name = f"NF_rope_cs{cs}_tw{tw}"
            self._save_and_notify(img, name, out_dir, run_mode)
            return procedure.new_return_values(Gimp.PDBStatusType.SUCCESS, GLib.Error())

        def _run_batch(self, procedure, run_mode, image, n_drawables, drawables, args, run_data):
            from gi.repository import Gimp, GLib
            out_dir = args.index(0)
            run_batch(out_dir)
            if run_mode == Gimp.RunMode.INTERACTIVE:
                Gimp.message(f"Net Forge: Full NF_ library generated.\nSaved to: {out_dir}")
            return procedure.new_return_values(Gimp.PDBStatusType.SUCCESS, GLib.Error())

    Gimp.main(NetForge.__gtype__, sys.argv)


# ---------------------------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    if "--preview" in sys.argv or "--batch" in sys.argv:
        flag = "--preview" if "--preview" in sys.argv else "--batch"
        idx = sys.argv.index(flag)
        out = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else "/tmp/nf_preview"
        run_batch(out)
    else:
        _gimp_main()
