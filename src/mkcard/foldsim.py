#!/usr/bin/env python3
"""Quarter-fold card simulator.

Tells you, for every candidate fold sequence, which quadrant of the printed sheet
lands on the closed card's front cover, on the back, and on each inside panel --
and in what orientation (as printed / rotated 180 / mirrored).

Why: with two perpendicular 180-degree folds the answer depends on fold order and
direction and is not guessable. Simulate, then look at the pixels.

Usage
    python3 foldsim.py card.pdf                 # rasterizes at 150 dpi for you
    python3 foldsim.py page-1.png [page-2.png]  # page 1 = the outside face
        [--folds h:top:back,v:left:back]        # simulate one sequence, save images
        [--out /tmp/card]                       # image prefix

Fold syntax: <axis>:<half-that-moves>:<direction>
    axis   h (horizontal crease, folds the top half down or the bottom half up)
           v (vertical crease, folds the left or right half across)
    half   top|bottom  for h;  left|right  for v
    dir    front (the moving half comes toward the viewer) | back (away from viewer)

With no --folds it prints the table for all 16 sequences.
"""
import argparse, itertools, os, shutil, subprocess, sys, tempfile
from PIL import Image, ImageChops, ImageStat

FLIP = {0: "as-printed", 1: "rot180", 2: "mirror-x", 3: "mirror-y", 4: "mirror-y+rot180",
        5: "mirror-x+rot180"}


class Layer:
    """One piece of paper: what you see from its front, what you see from its back."""

    def __init__(self, front, back, box):
        self.front, self.back, self.box = front, back, box

    def crop_to(self, box):
        x0, y0 = self.box[0], self.box[1]
        cut = lambda im: im.crop((box[0] - x0, box[1] - y0, box[2] - x0, box[3] - y0))
        return Layer(cut(self.front), cut(self.back), box)


def sheet_layer(outside, inside):
    """outside = the face you see first (page 1); inside = the other face."""
    box = (0, 0, outside.width, outside.height)
    return Layer(outside.crop(box), inside.crop(box).transpose(Image.FLIP_LEFT_RIGHT), box)


def fold(stack, axis, move, toward):
    cur = stack[0].box
    if axis == "v":
        c = (cur[0] + cur[2]) // 2
        halves = {"left": (cur[0], cur[1], c, cur[3]), "right": (c, cur[1], cur[2], cur[3])}
        stay, mov = ("right", "left") if move == "left" else ("left", "right")
        mirror = Image.FLIP_LEFT_RIGHT
    else:
        c = (cur[1] + cur[3]) // 2
        halves = {"top": (cur[0], cur[1], cur[2], c), "bottom": (cur[0], c, cur[2], cur[3])}
        stay, mov = ("bottom", "top") if move == "top" else ("top", "bottom")
        mirror = Image.FLIP_TOP_BOTTOM
    kept, moved = [], []
    for L in stack:
        for name, box in halves.items():
            inter = (max(L.box[0], box[0]), max(L.box[1], box[1]),
                     min(L.box[2], box[2]), min(L.box[3], box[3]))
            if inter[0] >= inter[2] or inter[1] >= inter[3]:
                continue
            sub = L.crop_to(inter)
            (moved if name == mov else kept).append(sub)
    flipped = [Layer(s.back.transpose(mirror), s.front.transpose(mirror), halves[stay])
               for s in reversed(moved)]
    return (flipped + kept) if toward == "front" else (kept + flipped)


def composite(stack, box):
    canvas = Image.new("RGBA", (max(b[2] for b in [box]) + 1, max(b[3] for b in [box]) + 1),
                       (255, 255, 255, 255))
    for L in reversed(stack):
        canvas.alpha_composite(L.front, (L.box[0], L.box[1]))
    return canvas.crop(box).convert("RGB")


def upscale(im, size):
    return im if im.size == size else im.resize(size, Image.LANCZOS)


def identify(panel, tiles):
    """Which printed quadrant/tile does this panel show, and how transformed."""
    p = panel.convert("RGB")
    if p.convert("L").getextrema()[0] > 250:
        return "blank"
    best = None
    for name, tile in tiles.items():
        variants = {
            0: tile,
            1: tile.rotate(180),
            2: tile.transpose(Image.FLIP_LEFT_RIGHT),
            3: tile.transpose(Image.FLIP_TOP_BOTTOM),
        }
        variants[4] = variants[3].rotate(180)
        variants[5] = variants[2].rotate(180)
        for code, im in variants.items():
            a = upscale(im, p.size).convert("RGB")
            err = sum(ImageStat.Stat(ImageChops.difference(a, p)).mean) / 3.0
            if best is None or err < best[0]:
                best = (err, name, code)
    if best[0] > 14:
        return f"unmatched({best[0]:.1f})"
    return f"{best[1]} {FLIP[best[2]]}"


def run(outside, inside, folds):
    st = [sheet_layer(outside, inside)]
    for f in folds[:-1]:
        st = fold(st, *f)
    after_penultimate = st
    st = fold(st, *folds[-1])
    front = composite(st, st[0].box)
    # Looking at the stack from behind means mirroring it: the layer nearest the
    # back-viewer is the LAST one in the stack, so the order has to be reversed as well
    # as each layer's faces swapped. Swapping faces alone leaves the front-most layer's
    # blank reverse on top, which reports every single-sided card's back as "blank".
    back_stack = [Layer(L.back, L.front, L.box) for L in reversed(st)]
    back = composite(back_stack, back_stack[0].box).transpose(Image.FLIP_LEFT_RIGHT)
    opened = composite(after_penultimate, after_penultimate[0].box)
    return front, back, opened


def tiles_of(page):
    w, h = page.size
    qw, qh = w // 2, h // 2
    return {"TL": page.crop((0, 0, qw, qh)), "TR": page.crop((qw, 0, w, qh)),
            "BL": page.crop((0, qh, qw, h)), "BR": page.crop((qw, qh, w, h))}


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("page", nargs="+", help="page image(s); page 1 = the outside face")
    ap.add_argument("--folds", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--dpi", type=int, default=150)
    a = ap.parse_args(argv)

    paths = list(a.page)
    tmpdir = None
    if len(paths) == 1 and paths[0].lower().endswith(".pdf"):
        tmpdir = tempfile.mkdtemp(prefix="foldsim-")          # keep the source folder clean
        prefix = os.path.join(tmpdir, "page")
        subprocess.run(["pdftoppm", "-r", str(a.dpi), "-png", paths[0], prefix], check=True)
        paths = [os.path.join(tmpdir, p) for p in sorted(os.listdir(tmpdir)) if p.endswith(".png")]
    outside = Image.open(paths[0]).convert("RGBA")
    inside = (Image.open(paths[1]).convert("RGBA") if len(paths) > 1
              else Image.new("RGBA", outside.size, (255, 255, 255, 255)))
    inside = upscale(inside, outside.size)
    tiles = tiles_of(outside.convert("RGB"))

    def cleanup():
        if tmpdir:
            shutil.rmtree(tmpdir, ignore_errors=True)

    if a.folds:
        seq = []
        for spec in a.folds.split(","):
            axis, move, toward = spec.split(":")
            seq.append((axis, move, toward))
        front, back, opened = run(outside, inside, seq)
        w2 = opened.width // 2
        print(f"front  : {identify(front, tiles)}")
        print(f"back   : {identify(back, tiles)}")
        print(f"inside : left {identify(opened.crop((0, 0, w2, opened.height)), tiles)}"
              f" | right {identify(opened.crop((w2, 0, opened.width, opened.height)), tiles)}")
        if a.out:
            for nm, im in (("front", front), ("back", back), ("opened", opened)):
                im.save(f"{a.out}-{nm}.png")
                print("wrote", f"{a.out}-{nm}.png")
        cleanup()
        return

    print("sequence                                  | front            | inside L / R")
    for first in itertools.product(["h"], ["top", "bottom"], ["front", "back"]):
        for second in itertools.product(["v"], ["right", "left"], ["front", "back"]):
            front, back, opened = run(outside, inside, [first, second])
            w2 = opened.width // 2
            L = identify(opened.crop((0, 0, w2, opened.height)), tiles)
            R = identify(opened.crop((w2, 0, opened.width, opened.height)), tiles)
            print(f"f1 {first[1]:6s}/{first[2]:5s} f2 {second[1]:5s}/{second[2]:5s}"
                  f"  | {identify(front, tiles):16s} | {L} / {R}")
    cleanup()


if __name__ == "__main__":
    main(sys.argv[1:])
