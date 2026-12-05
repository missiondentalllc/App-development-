#!/usr/bin/env python3
"""
PLA + TPU anchor test-coupon generator (Bambu Lab P3C / any multi-tool printer).

Each coupon is two PLA tabs joined by a flexible TPU strip. The TPU reaches
into each PLA tab with an "anchor" shape. Pull-test and bend-test the coupons
to find which anchor style and size holds best for each TPU hardness.

Output (in --out folder):
  coupons.3mf        One object per coupon, each with a PLA part (filament 1)
                     and a TPU part (filament 2). Opens in Bambu Studio,
                     OrcaSlicer and PrusaSlicer.
  plate_PLA.stl      All PLA parts, laid out (fallback import)
  plate_TPU.stl      All TPU parts, laid out (fallback import)
  layout.md          Which coupon is where
  results.csv        Blank sheet for recording test results

Coupon layout (side view, X = length, Z = height):

        PLA tab            TPU flex          PLA tab
   +----------------+                   +----------------+
   |                |                   |                |   <- PLA covers
   |      +---------+-------------------+---------+      |      the anchor
   +------+  anchor   TPU strip on bed     anchor +------+
          <-depth->                       <-depth->

Requires: pip install manifold3d trimesh numpy
"""

from __future__ import annotations

import argparse
import csv
import math
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold

SEG = 48  # circle smoothness


# --------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------

@dataclass
class Dims:
    tab_len: float = 22.0      # length of each PLA tab (X)
    tab_w: float = 14.0        # coupon width (Y)
    tab_h: float = 6.0         # PLA tab height (Z)
    gap: float = 12.0          # free flex length of TPU between tabs
    strip_w: float = 10.0      # TPU strip width
    strip_t: float = 2.0       # TPU strip thickness (sits on the bed)
    dot_d: float = 1.6         # label dot diameter
    dot_depth: float = 0.6     # label dot depth
    hole_d: float = 5.0        # hook hole for pull testing
    hole_x: float = 6.0        # hook hole distance from coupon end
    dot_x: float = 12.0        # label dots distance from coupon end

    @property
    def length(self) -> float:
        return 2 * self.tab_len + self.gap


STYLES = {
    # key: (row number = right-tab dot count, description)
    "butt":     (1, "Control: TPU only touches the PLA end face. No anchor."),
    "tongue":   (2, "Plain rectangular TPU tongue under the PLA (bond only, no lock shape)."),
    "dovetail": (3, "Dovetail: narrow neck, wider inside the PLA."),
    "tkey":     (4, "T-key: stem plus a wide crossbar locked inside the PLA."),
    "rivet":    (5, "Rivet: tongue plus 2 TPU pillars through the PLA with countersunk caps."),
}


# --------------------------------------------------------------------------
# Geometry helpers
# --------------------------------------------------------------------------

def box(x0, y0, z0, x1, y1, z1) -> Manifold:
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def prism(points_xy, z0, z1) -> Manifold:
    """Extrude a 2D polygon (counter-clockwise points) from z0 to z1."""
    return CrossSection([points_xy]).extrude(z1 - z0).translate([0, 0, z0])


def anchor_right_side(style: str, depth: float, d: Dims) -> Manifold | None:
    """
    TPU anchor shape going into a PLA tab. Built for the tab whose inner
    face sits at x = 0 and extends toward +x. Mirrored for the other tab.
    """
    t = d.strip_t
    hw = d.strip_w / 2
    if style == "butt":
        return None
    if style == "tongue":
        return box(0, -hw, 0, depth, hw, t)
    if style == "dovetail":
        neck = 3.0                       # half-width at the PLA face
        wide = min(hw, d.tab_w / 2 - 1.2)  # half-width at the deep end
        pts = [(0, -neck), (depth, -wide), (depth, wide), (0, neck)]
        return prism(pts, 0, t)
    if style == "tkey":
        bar_len = 2.5
        stem_hw = 2.5
        bar_hw = d.tab_w / 2 - 1.0       # leaves 1 mm PLA wall on each side
        stem_len = max(depth - bar_len, 1.0)
        stem = box(0, -stem_hw, 0, stem_len, stem_hw, t)
        bar = box(stem_len, -bar_hw, 0, stem_len + bar_len, bar_hw, t)
        return stem + bar
    if style == "rivet":
        tongue = box(0, -hw, 0, depth, hw, t)
        r = 0.75 + 0.125 * depth         # S=1.25, M=1.5, L=1.75 mm radius
        cx = max(depth - r - 0.5, r + 0.3)
        cap_h = 1.0
        shaft_h = d.tab_h - t - cap_h
        out = tongue
        for cy in (-2.5, 2.5):
            shaft = Manifold.cylinder(shaft_h, r, r, SEG).translate([cx, cy, t])
            cap = Manifold.cylinder(cap_h, r, r + cap_h, SEG).translate([cx, cy, d.tab_h - cap_h])
            out = out + shaft + cap
        return out
    raise ValueError(f"unknown style {style}")


def dots(n: int, x_center: float, d: Dims) -> Manifold | None:
    """n label dots in a row along Y, cut into the top of a tab."""
    if n <= 0:
        return None
    spacing = d.dot_d + 1.0
    out = None
    for i in range(n):
        y = (i - (n - 1) / 2) * spacing
        c = Manifold.cylinder(d.dot_depth + 0.01, d.dot_d / 2, d.dot_d / 2, 24).translate(
            [x_center, y, d.tab_h - d.dot_depth])
        out = c if out is None else out + c
    return out


def make_coupon(style: str, depth: float, size_dots: int, d: Dims):
    """Return (pla, tpu) Manifolds for one coupon, origin at its min corner."""
    L = d.length
    left_face = d.tab_len            # inner face of left tab
    right_face = d.tab_len + d.gap   # inner face of right tab
    hw_tab = d.tab_w / 2
    hw = d.strip_w / 2

    left_tab = box(0, -hw_tab, 0, left_face, hw_tab, d.tab_h)
    right_tab = box(right_face, -hw_tab, 0, L, hw_tab, d.tab_h)

    tpu = box(left_face, -hw, 0, right_face, hw, d.strip_t)
    a = anchor_right_side(style, depth, d)
    if a is not None:
        tpu = tpu + a.translate([right_face, 0, 0])
        tpu = tpu + a.mirror([1, 0, 0]).translate([left_face, 0, 0])

    pla = (left_tab + right_tab) - tpu

    # Hook holes for pull testing, one near each end
    for hx in (d.hole_x, L - d.hole_x):
        pla = pla - Manifold.cylinder(d.tab_h + 2, d.hole_d / 2, d.hole_d / 2, SEG).translate([hx, 0, -1])

    # Labels: left tab = size (1-3 dots), right tab = style number (1-5 dots)
    for m in (dots(size_dots, d.dot_x, d), dots(STYLES[style][0], L - d.dot_x, d)):
        if m is not None:
            pla = pla - m

    shift = [0, hw_tab, 0]
    return pla.translate(shift), tpu.translate(shift)


# --------------------------------------------------------------------------
# Export
# --------------------------------------------------------------------------

def to_trimesh(m: Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3],
                           faces=np.asarray(mesh.tri_verts), process=False)


def write_3mf(path: Path, objects, plate_center):
    """
    objects: list of (name, x, y, [(part_name, filament, Trimesh), ...])
    Writes a 3MF where each object holds several parts, each part assigned
    to a filament (PrusaSlicer-style config, also read by Bambu Studio /
    OrcaSlicer).
    """
    model = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
             'xmlns:slic3rpe="http://schemas.slic3r.org/3mf/2017/06">',
             ' <metadata name="slic3rpe:Version3mf">1</metadata>',
             ' <metadata name="Application">hybrid-flex coupon_generator</metadata>',
             ' <resources>']
    config = ['<?xml version="1.0" encoding="UTF-8"?>', '<config>']
    build = [' <build>']

    for oid, (name, ox, oy, parts) in enumerate(objects, start=1):
        # Center each object's mesh on its own XY origin; place via build transform.
        all_v = np.vstack([p[2].vertices for p in parts])
        cx = (all_v[:, 0].min() + all_v[:, 0].max()) / 2
        cy = (all_v[:, 1].min() + all_v[:, 1].max()) / 2

        verts, tris, ranges = [], [], []
        vbase = tbase = 0
        for part_name, filament, tm in parts:
            v = tm.vertices - [cx, cy, 0]
            verts.append(v)
            tris.append(tm.faces + vbase)
            ranges.append((part_name, filament, tbase, tbase + len(tm.faces) - 1))
            vbase += len(v)
            tbase += len(tm.faces)
        V = np.vstack(verts)
        T = np.vstack(tris)

        model.append(f'  <object id="{oid}" type="model" name="{name}"><mesh><vertices>')
        model.extend(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in V)
        model.append('</vertices><triangles>')
        model.extend(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in T)
        model.append('</triangles></mesh></object>')

        tx = plate_center[0] + ox + cx
        ty = plate_center[1] + oy + cy
        build.append(f'  <item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {tx:.4f} {ty:.4f} 0" printable="1"/>')

        config.append(f' <object id="{oid}" instances_count="1">')
        config.append(f'  <metadata type="object" key="name" value="{name}"/>')
        config.append('  <metadata type="object" key="extruder" value="1"/>')
        for part_name, filament, first, last in ranges:
            config.append(f'  <volume firstid="{first}" lastid="{last}">')
            config.append(f'   <metadata type="volume" key="name" value="{part_name}"/>')
            config.append('   <metadata type="volume" key="volume_type" value="ModelPart"/>')
            config.append('   <metadata type="volume" key="matrix" '
                          'value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>')
            config.append(f'   <metadata type="volume" key="extruder" value="{filament}"/>')
            config.append('  </volume>')
        config.append(' </object>')

    model.append(' </resources>')
    build.append(' </build>')
    model.extend(build)
    model.append('</model>')
    config.append('</config>')

    content_types = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                     '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                     '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                     '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
                     '<Default Extension="config" ContentType="application/xml"/>'
                     '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            '</Relationships>')

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", "\n".join(model))
        z.writestr("Metadata/Slic3r_PE_model.config", "\n".join(config))


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="Generate PLA+TPU anchor test coupons.")
    ap.add_argument("--out", default="output", help="output folder")
    ap.add_argument("--depths", default="4,6,8", help="anchor depths in mm (S,M,L)")
    ap.add_argument("--strip-thickness", type=float, default=2.0, help="TPU strip thickness, mm")
    ap.add_argument("--gap", type=float, default=12.0, help="free TPU flex length, mm")
    ap.add_argument("--spacing", type=float, default=6.0, help="space between coupons, mm")
    ap.add_argument("--plate", default="128,128", help="plate center X,Y in mm (P3C: 128,128)")
    ap.add_argument("--tpu", default="", help="TPU label for file names, e.g. 95A")
    args = ap.parse_args()

    d = Dims(strip_t=args.strip_thickness, gap=args.gap)
    if d.strip_t >= d.tab_h - 1.5:
        raise SystemExit("strip thickness too large for 6 mm tabs")
    depths = [float(x) for x in args.depths.split(",")]
    if len(depths) > 3:
        raise SystemExit("use at most 3 depths (labelled with 1-3 dots)")
    if max(depths) > d.tab_len - d.dot_x - 1:
        raise SystemExit(f"depth too large; keep it at or under {d.tab_len - d.dot_x - 1:g} mm")
    plate_center = [float(v) for v in args.plate.split(",")]
    size_names = ["S", "M", "L"]

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    suffix = f"_{args.tpu}" if args.tpu else ""

    # Build the grid: one row per style, one column per size.
    rows = list(STYLES.keys())
    pitch_x = d.length + args.spacing
    pitch_y = d.tab_w + args.spacing
    grid_w = len(depths) * pitch_x - args.spacing
    grid_h = len(rows) * pitch_y - args.spacing
    if grid_w > 250 or grid_h > 250:
        raise SystemExit(f"layout {grid_w:.0f} x {grid_h:.0f} mm is larger than the P3C plate")

    objects, pla_all, tpu_all, records = [], [], [], []
    for r, style in enumerate(rows):
        for c, depth in enumerate(depths):
            size_dots = c + 1
            label = f"{style}-{size_names[c]}" if style != "butt" else f"butt-{c + 1}"
            pla, tpu = make_coupon(style, depth, size_dots, d)
            ox = c * pitch_x - grid_w / 2
            oy = (len(rows) - 1 - r) * pitch_y - grid_h / 2
            pla_tm, tpu_tm = to_trimesh(pla), to_trimesh(tpu)
            for tm in (pla_tm, tpu_tm):
                assert tm.is_watertight, f"{label} mesh not watertight"
            objects.append((label, ox, oy, [("PLA", 1, pla_tm), ("TPU", 2, tpu_tm)]))
            move = [plate_center[0] + ox, plate_center[1] + oy, 0]
            pla_all.append(pla_tm.copy().apply_translation(move))
            tpu_all.append(tpu_tm.copy().apply_translation(move))
            contact = tpu.volume() - (d.strip_w * d.gap * d.strip_t)
            records.append(dict(coupon=label, style=style, row=r + 1, column=c + 1,
                                anchor_depth_mm="" if style == "butt" else depth,
                                left_dots=size_dots, right_dots=STYLES[style][0],
                                tpu_in_pla_mm3=round(max(contact, 0), 1)))

    write_3mf(out / f"coupons{suffix}.3mf", objects, plate_center)
    trimesh.util.concatenate(pla_all).export(out / f"plate_PLA{suffix}.stl")
    trimesh.util.concatenate(tpu_all).export(out / f"plate_TPU{suffix}.stl")

    # Layout legend
    lines = [f"# Coupon layout{(' - TPU ' + args.tpu) if args.tpu else ''}", "",
             "Rows go from the back of the plate (style 1, butt) to the front (style 5, rivet).",
             "Columns go left to right: S, M, L. If coupons get mixed up, read the dots on top:",
             "- **Left tab dots** = size (1 = S, 2 = M, 3 = L). Butt joints are repeats 1-3.",
             "- **Right tab dots** = style number.", "",
             "| Style # | Style | What it is |", "|---|---|---|"]
    for k, (n, desc) in STYLES.items():
        lines.append(f"| {n} | {k} | {desc} |")
    lines += ["", "| Size | Anchor depth |", "|---|---|"]
    for i, dep in enumerate(depths):
        lines.append(f"| {size_names[i]} ({i + 1} dot{'s' if i else ''}) | {dep:g} mm |")
    lines += ["", f"Coupon: {d.length:g} x {d.tab_w:g} x {d.tab_h:g} mm. "
              f"TPU strip {d.strip_w:g} mm wide x {d.strip_t:g} mm thick, {d.gap:g} mm free length.",
              f"Plate area used: {grid_w:.0f} x {grid_h:.0f} mm."]
    (out / f"layout{suffix}.md").write_text("\n".join(lines) + "\n")

    with open(out / f"results{suffix}.csv", "w", newline="") as f:
        cols = list(records[0].keys()) + [
            "tpu_hardness", "printed_ok(y/n)", "pull_fail_kg", "failure_mode(peel/tear/pull-out/PLA-break)",
            "bend_cycles_to_fail", "notes"]
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for rec in records:
            w.writerow({**rec, "tpu_hardness": args.tpu})

    print(f"Wrote {len(objects)} coupons to {out}/")
    for rec in records:
        print(f"  {rec['coupon']:<12} TPU inside PLA: {rec['tpu_in_pla_mm3']:>6} mm^3")


if __name__ == "__main__":
    main()
