# gimp-net-forge

**Net Fabric Alpha Pattern Generator for GIMP 3.x**  
Part of the AriochSnowpaw GIMP Toolset — companion to [gimp-fx-sprites](https://github.com/AriochSnowpaw/gimp-fx-sprites)

Generates tileable alpha-channel net, mesh, and fabric knockout patterns for use as GIMP patterns or layer masks. Particularly suited for Second Life and OpenSim texture production.

---

## Pattern Types

| Generator | Description | Geometry |
|---|---|---|
| **Diamond / Fishnet** | Classic 45° fishnet, optional knotted intersections | Sum/difference coordinates — exact period at any cell size |
| **Hexagonal** | Honeycomb / chainmail mesh | Segment-distance edge detection; hex_r presets chosen for minimal irrational error |
| **Oval Mesh** | Grid of oval outlines — lace, soft fabric | Ellipse ring band with guaranteed transparent tile edges |
| **Rope / Macramé** | Orthogonal threads with circular knot reinforcements | Plain modular arithmetic — always clean |

All patterns verified seamless by visual 4×4 tileability inspection.

---

## Install

1. Copy `gimp-net-forge.py` to your GIMP plug-ins folder:
   - **Windows:** `%APPDATA%\GIMP\2.10\plug-ins\`
   - **Linux:** `~/.config/GIMP/2.10/plug-ins/`
   - **macOS:** `~/Library/Application Support/GIMP/2.10/plug-ins/`
2. Make executable (Linux/macOS): `chmod +x gimp-net-forge.py`
3. Restart GIMP
4. Access via: `Filters → Runestone → Net Forge`

---

## Keeping Patterns Organised (No Jumble with Stock Patterns)

Add a dedicated folder to GIMP's pattern search path:

1. `Edit → Preferences → Folders → Patterns`
2. Click **+** and point it at your custom folder (e.g. `Documents/GIMP/NetForgePatterns/`)
3. Run `Filters → Runestone → Net Forge → Batch — Full NF_ Library` and target that folder
4. All patterns are prefixed `NF_` so they cluster together alphabetically in the Pattern dialog
5. Refresh: `Windows → Dockable Dialogs → Patterns → Refresh`

---

## Standalone / Batch (no GIMP required)

Requires [Pillow](https://pillow.readthedocs.io/): `pip install Pillow`

```bash
python3 gimp-net-forge.py --batch /path/to/output/folder
```

Generates the full `NF_` library as PNGs. Useful for previewing, CI, or bulk production outside GIMP.

---

## Parameters

### Diamond
| Parameter | Range | Default | Notes |
|---|---|---|---|
| cell-size | 8–128 px | 24 | Diamond cell size; output tile is cell-size × cell-size |
| thread-width | 1–24 px | 3 | Thread line width |
| knots | 0/1 | 0 | Reinforced circles at intersections |
| repeat | 1–16 | 1 | Output = repeat × cell-size per axis |

### Hexagonal
| Parameter | Range | Default | Notes |
|---|---|---|---|
| hex-r | 4–64 px | 15 | Hex circumradius; recommended: 11, 15, 26 |
| thread-width | 1–16 px | 3 | Edge thread width |
| repeat | 1–16 | 2 | Tiles in output |

> **Note on hex_r presets:** Values 11, 15, and 26 are chosen because `hex_r × √3` falls very close to an integer (errors: 0.053, 0.019, 0.033 px respectively), minimising the rounding artefact in the vertical repeat. Other values work but may show a faint horizontal seam at high zoom.

### Oval Mesh
| Parameter | Range | Default | Notes |
|---|---|---|---|
| cell-size | 8–128 px | 24 | Grid cell spacing |
| thread-width | 1–24 px | 3 | Ellipse ring width |
| v-squeeze | 0.2–2.0 | 0.7 | Shape: 0.4 = wide oval, 0.7 = lozenge, 1.0 = circle, 1.3 = tall |
| repeat | 1–16 | 1 | Tiles in output |

### Rope / Macramé
| Parameter | Range | Default | Notes |
|---|---|---|---|
| cell-size | 8–128 px | 32 | Grid cell spacing |
| thread-width | 1–24 px | 5 | Thread thickness |
| knot-scale | 1.0–5.0 | 2.2 | Knot radius as multiple of thread half-width |
| repeat | 1–16 | 1 | Tiles in output |

---

## Using Patterns as Layer Knockouts in GIMP

### Method 1 — Direct fill
1. Add a new transparent layer above your base
2. `Edit → Fill with Pattern` → choose your `NF_` pattern
3. Set layer Mode to **Erase**

### Method 2 — Layer mask
1. Select your base layer → `Layer → Mask → Add Layer Mask → White (full opacity)`
2. With mask active: `Edit → Fill with Pattern` using your `NF_` pattern
3. The pattern holes become transparent, revealing the layer below

### SL / OpenSim texture workflow
- Output tiles are intentionally small (16–216 px); SL repeats them automatically
- Upload as PNG to preserve alpha; use the **Repeats** slider in-world to scale
- For PBR materials: use the pattern as the Opacity/Alpha channel input
- Thread colour is neutral grey — tint in-world to any colour without re-uploading

---

## Batch Output — Default Library

| Pattern | Tile Size | Description |
|---|---|---|
| NF_diamond_fine | 16×16 | Fine fishnet, 2px threads |
| NF_diamond_std | 24×24 | Standard fishnet, 3px threads |
| NF_diamond_chunky | 32×32 | Chunky fishnet, 4px threads |
| NF_diamond_knotted | 24×24 | Knotted intersections |
| NF_diamond_knotted_lg | 48×48 | Large knotted fishnet |
| NF_hex_fine | 132×38 | Fine honeycomb (hex_r=11) |
| NF_hex_std | 180×52 | Standard honeycomb (hex_r=15) |
| NF_hex_bold | 156×45 | Bold honeycomb (hex_r=26) |
| NF_oval_wide | 24×24 | Wide oval (v-squeeze=0.45) |
| NF_oval_std | 24×24 | Standard lozenge (v-squeeze=0.70) |
| NF_oval_tall | 24×24 | Tall oval (v-squeeze=1.10) |
| NF_oval_circle | 24×24 | Circular oval (v-squeeze=1.00) |
| NF_rope_fine | 16×16 | Fine rope net |
| NF_rope_std | 32×32 | Standard macramé |
| NF_rope_bold | 48×48 | Bold rope net |

---

## Technical Notes

**Why tiles are not power-of-2:** Output is `N × cell_size` (the natural period), not a fixed 128px. This guarantees zero seams. GIMP and SL both tile bitmaps at any size. If you need a specific canvas size, use the `repeat` parameter to get close, or scale in GIMP after loading.

**Hex irrational period:** A regular hexagonal grid has row height `hex_r × √3`, which is irrational. The tile height is rounded to the nearest integer. Recommended `hex_r` values (11, 15, 26) minimise this rounding error to under 0.054 px — imperceptible in practice.

**Diamond geometry:** Uses sum/difference coordinates `(x+y) % cs` and `(x−y) % cs` rather than rotation, giving a true 45° fishnet with exact integer period. No floating-point seam artefacts possible.

---

## License

MIT — free to use, modify, and distribute.  
Credit appreciated: `AriochSnowpaw / Runestone Estate`

---

## Changelog

**v1.1.0** — Geometry engine rewrite. All four generators verified tileable.  
- Diamond: switched to sum/difference coordinate method  
- Hex: segment-distance edge detection; curated hex_r presets  
- Oval: ellipse ring with `ao = cs/2 − 1.5` and strict `<` outer bound  
- Rope: confirmed correct; unchanged  

**v1.0.0** — Initial release (broken tiling, superseded)
