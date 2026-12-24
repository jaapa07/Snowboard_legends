# Riders from TripoSG

The nine riders are generated here, on the CPU of a normal machine, with open models. Nothing is uploaded anywhere.

| Step | Script | Result |
|---|---|---|
| 1. text → drawing (front, A-pose, white background) | `enc.py` + `gen.py` (FLUX.2 klein 4B, prompts in `prompts.py`, 768×1024, 4 steps, seed 1) | `img/<id>_s1.png` |
| 2. cut the figure out | `cut.py img/<id>_s1.png img/<id>_sq.png` | square picture on white + mask |
| 3. drawing → 3D shape | `tsg.py w/triposg 30 42 256 img/<id>_sq.png:mesh/<id>.npz` (30 steps, seed 42, 256 grid) | dense mesh |
| 4. scale, landmarks, clay views | `views.py <id> mesh/<id>.npz img/<id>_s1.png <height m>` | `work/<id>/` |
| 5. 10 000 triangle model | `lowpoly.py <id>` | `lo.npz` |
| 6. texture layout: the face gets 2.5× the sharpness of the body; small folds of the face are smoothed | `uvmap.py <id>` | `lo.npz` |
| 7. project the drawing on the front | `align.py <id> <drawing> <mask>` | `paint_front.png` |
| 8. paint back and profiles over the clay views | `gen.py` with `jobs_backs.py` (one description per rider that names the colour of every piece; references `concept.png` + `clay_turn.png`, 896×640) | `paint_turn.png` |
| 9. bake the views into one 1024 texture | `tex.py <id> 1024` | `tex.png` |
| 10. store for the game | `pack.py <id> source_art/tripo/<id>.npz`, `tex.png` → `assets/textures/riders/<id>.png` | versioned |
| 11. skeleton, weights, clips, GLB | `tools/blenv/bin/python tools/blender/build_riders.py <id>` (uses `tripo_rider.py`) | `assets/models/riders/<id>.glb` |

`prep.sh <id> <drawing> <size>` runs steps 4–7 and `finish.sh <id>` steps 9–11 (then `godot --headless --path . --import`). `zoom.py`, `show.py` and `look.py` make the pictures to check by eye.
Sizes used: niko 1.0, pippa 0.92, boro 1.16, yuki 0.97, zed 1.03, taro 1.08, kaito 1.05, mika 0.96, luna 0.97.
Mika and Luna use a second drawing (`<id>_b`). `fix_shape.py` repairs two shapes by hand: Mika's pompom (only half of it came out) and Zed's visor (dented); `glow.py` makes the light mask of Zed's eyes and lines.

How `tex.py` decides the colour of every point: the front drawing rules wherever it sees the surface; the painted views only add what the drawing does not show,
after being brought to its colours. A painting may not invent clothes: each colour must exist in the drawing at about that height and next to what another view shows.
What no view sees takes the colour most of the surface around it has.

Steps 1–9 need the model weights (about 20 GB, not versioned) and Python with PyTorch, diffusers, transformers, scikit-image, scipy, trimesh, embreex, pymeshlab and xatlas.
Step 11 only needs what is in the repository, so the game's models can be rebuilt without the generators.

Pinned versions (`dl.py` checks the sha256 of every large file):

- `VAST-AI/TripoSG` weights `2c1c516d22d58db486a058d98d31bb6177344e06`, code `a2fce33522cebc080247ad35ab811aeeedc19581` (MIT; its image encoder is DINOv2, Apache-2.0)
- `black-forest-labs/FLUX.2-klein-4B` `e7b7dc27f91deacad38e78976d1f2b499d76a294` (Apache-2.0)

Two optional parts of the TripoSG repository are deliberately not used because their licences forbid commercial use:
the `diso` mesh extractor (replaced by marching cubes from scikit-image) and the `RMBG-1.4` background remover (replaced by `cut.py`).
Set `TRIPOSG_CODE` to the folder of the TripoSG repository.
