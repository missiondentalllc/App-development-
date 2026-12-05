# Hybrid Flex: PLA + TPU anchor test coupons

Phase 1 of the hybrid PLA/TPU print-in-place toy project. Before building the
automatic joint-swap tool, we need to know **which TPU anchor shape holds best
inside PLA**, for each TPU hardness. This folder makes a test plate that answers that.

![Coupon styles](coupon_preview.png)

## What's on the plate

15 coupons, 56 × 14 × 6 mm each. Every coupon has two PLA tabs joined by a TPU strip
(10 mm wide, 2 mm thick, 12 mm free length). The TPU reaches into each PLA tab with an anchor:

| # | Style | Idea |
|---|---|---|
| 1 | Butt (×3) | Control. TPU only touches the PLA end face. Shows how weak a plain bond is. |
| 2 | Tongue | Flat TPU tongue under the PLA. Tests bonding between layers only. |
| 3 | Dovetail | Narrow neck, wider inside the PLA. Locks against pulling. |
| 4 | T-key | Stem plus a wide crossbar inside the PLA. |
| 5 | Rivet | Tongue plus two TPU pillars through the PLA with countersunk caps. Locks in every direction. |

Each anchored style comes in 3 sizes: **S = 4 mm, M = 6 mm, L = 8 mm** deep.
**Dots on top** identify each coupon: left tab = size (1–3 dots), right tab = style number (1–5 dots).
Each tab has a 5 mm **hook hole** for pull testing. See `output/layout.md` for the plate map.

All shapes print without supports. The TPU sits on the bed, and the PLA prints over it,
so the main contact faces are horizontal (the strong bonding direction).

## Ready-to-print files (`output/`)

| File | Use |
|---|---|
| `coupons.3mf` | **Start here.** 15 objects, each with a PLA part (filament 1) and a TPU part (filament 2), already placed on a 256 mm plate. |
| `plate_PLA.stl` + `plate_TPU.stl` | Backup if the 3MF doesn't keep the filament assignments. |
| `results.csv` | Score sheet. Open in Excel or Google Sheets. |
| `layout.md` | Plate map and legend. |

## Printing on the P3C

1. **Dry the TPU** first, following the filament maker's drying guidance. The AMS 3P keeps it sealed but doesn't dry it.
2. Load **PLA** in a normal slot. Load **TPU** in a slot with a bypass port (**not slot 2 or 6**). For TPU softer than 95A, use the 2.85 mm TPU PrintTool.
3. Open `coupons.3mf` in Bambu Studio. Check that each coupon shows two parts: **PLA → PLA filament, TPU → TPU filament**. If not, select each TPU part and set its filament.
   - **Backup:** drag in `plate_PLA.stl` and `plate_TPU.stl` together. Answer **Yes** to "load as a single object with multiple parts", then set the TPU part to the TPU filament.
4. Use Bambu's built-in PLA and TPU profiles. No supports, no brim needed.
5. Print one plate **per TPU hardness** you're testing (95A, 85A, 75A). Write the hardness on the plate.

Estimated print time is about 3.5 hours (estimated in PrusaSlicer; the P3C will differ).

## Testing (fill in `results.csv`)

Let parts rest **24 hours** after printing before you test.

**1. Print check.** Did the coupon print cleanly, with no gaps where TPU meets PLA? (y/n)

**2. Pull test.** Hang one hook hole on a fixed bolt or hook, put a **digital luggage scale** in the other,
and pull slowly in a straight line. Record the **peak kg** when it fails, and **how** it failed:
- *peel*: TPU separated cleanly from the PLA (the bond failed)
- *pull-out*: the anchor slid out of its pocket (the lock shape failed)
- *tear*: the TPU itself tore (best result: the joint is stronger than the TPU)
- *PLA-break*: the PLA cracked around the anchor (the PLA walls are too thin)

**3. Bend test** (use a second plate). Fold the TPU strip 90° each way, back and forth.
Count cycles until you see whitening, cracking or separation at the PLA edge. Stop at 1,000.

**What "good" looks like:** the TPU **tears** before the anchor lets go, and the strip survives
1,000 bends. The smallest anchor that passes both tests becomes the default for the toy tool.

## Regenerate or customize

```
pip install -r requirements.txt
python3 coupon_generator.py --out output_95A --tpu 95A
python3 coupon_generator.py --depths 5,7,9 --strip-thickness 1.6 --gap 15
```

| Option | Default | Meaning |
|---|---|---|
| `--depths` | `4,6,8` | Anchor depths in mm, up to 3 (max 9) |
| `--strip-thickness` | `2.0` | TPU strip thickness in mm |
| `--gap` | `12` | Free flex length of TPU in mm |
| `--tpu` | none | Label added to file names, e.g. `95A` |
| `--plate` | `128,128` | Plate center in mm |

## Verification status

- Meshes are watertight, and PLA and TPU have zero overlap (checked with `manifold3d`).
- `coupons.3mf` was sliced in **PrusaSlicer 2.7** on a 256 mm bed with two extruders: every coupon placed correctly, PLA on tool 1, TPU on tool 2, no errors.
- **Not yet opened in Bambu Studio** (it wasn't available in the build environment). If Bambu Studio drops the filament assignment, use the STL backup in step 3.

## Next

Phase 2: the joint-swap tool. It will take a toy STL, replace the marked joints
with TPU, and add the winning anchor style at the winning size from these tests.
