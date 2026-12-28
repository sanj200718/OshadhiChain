"""
Calibrate the photo-fraud thresholds with YOUR real photos.

Folder layout (one sub-folder per physical batch/lot, 2+ photos each, ideally 3+ lots):

    photos/
        lot_A/   a1.jpg  a2.jpg  a3.jpg      <- same Ashwagandha roots, different angle / light / distance
        lot_B/   b1.jpg  b2.jpg  b3.jpg      <- another lot
        fake_mix/ f1.jpg f2.jpg              <- (optional) a look-alike herb or diluted/mixed material

Run:   python tools/calibrate_photos.py photos/
It scores every pair of photos with the SAME formula the app uses and tells you:
  * same-lot pairs     -> should be judged 'same'      (otherwise: false alarms)
  * different-lot pairs -> should be judged 'different' (otherwise: missed fraud)
and finds the best PHOTO_RULE / PHOTO_HAMMING_LIMIT / PHOTO_COLOR_MIN_SIM for your photos.
"""
import itertools
import os
import sys

import imagehash
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import config                                    # noqa: E402
from app.traceability import color_similarity, looks_different  # noqa: E402
from PIL import Image                                     # noqa: E402
import io                                                 # noqa: E402

EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp")


def load(folder):
    lots = {}
    for lot in sorted(os.listdir(folder)):
        d = os.path.join(folder, lot)
        if not os.path.isdir(d):
            continue
        items = []
        for f in sorted(os.listdir(d)):
            if f.lower().endswith(EXT):
                img = Image.open(os.path.join(d, f)).convert("RGB")
                img.thumbnail((1600, 1600))                     # same preprocessing as the app
                buf = io.BytesIO()
                img.save(buf, "JPEG", quality=85)
                data = buf.getvalue()
                items.append((f"{lot}/{f}", data, imagehash.phash(Image.open(io.BytesIO(data)))))
        if items:
            lots[lot] = items
    return lots


def pairs(a, b=None):
    seq = itertools.combinations(a, 2) if b is None else itertools.product(a, b)
    for x, y in seq:
        yield x[0], y[0], int(x[2] - y[2]), color_similarity(x[1], y[1])


def pct(vals, q):
    return float(np.percentile(vals, q))


def main():
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        sys.exit(__doc__)
    lots = load(sys.argv[1])
    if len(lots) < 2 or not any(len(v) >= 2 for v in lots.values()):
        sys.exit("Need at least 2 lot folders, and at least one with 2+ photos. See the instructions above.")

    same, diff = [], []
    for items in lots.values():
        same += list(pairs(items))
    for a, b in itertools.combinations(lots.values(), 2):
        diff += list(pairs(a, b))

    print(f"\nLots: {len(lots)} | photos: {sum(map(len, lots.values()))} | same-lot pairs: {len(same)} | different-lot pairs: {len(diff)}")
    L, S = config.PHOTO_HAMMING_LIMIT, config.PHOTO_COLOR_MIN_SIM
    print(f"Current thresholds: PHOTO_HAMMING_LIMIT={L}  PHOTO_COLOR_MIN_SIM={S}\n")

    def judged(r, rule, L, S):
        return looks_different(r[2], r[3], rule, L, S)

    for title, rows in (("SAME lot (want: 'same')", same), ("DIFFERENT lots (want: 'different')", diff)):
        if not rows:
            continue
        ds = [r[2] for r in rows]; ss = [r[3] for r in rows]
        print(f"{title}\n  shape distance : min {min(ds)}  median {np.median(ds):.0f}  max {max(ds)}\n  colour sim     : min {min(ss):.2f}  median {np.median(ss):.2f}  max {max(ss):.2f}")
    cur = config.PHOTO_RULE
    fa = [r for r in same if judged(r, cur, L, S)]
    miss = [r for r in diff if not judged(r, cur, L, S)]
    print(f"\nWith your current settings (rule={cur}):\n  false alarms (same lot flagged)    : {len(fa)}/{len(same)}")
    print(f"  missed fraud (different lot passed): {len(miss)}/{len(diff)}")
    for r in fa[:5]:
        print(f"    false alarm: {r[0]}  vs  {r[1]}  (distance {r[2]}, colour {r[3]:.2f})")
    for r in miss[:5]:
        print(f"    missed     : {r[0]}  vs  {r[1]}  (distance {r[2]}, colour {r[3]:.2f})")

    # --- grid search: best rule + thresholds. Score = false-alarm rate + missed-fraud rate
    #     (false alarms weighted a bit higher: honest handlers should rarely be accused). ---
    best = None
    for rule in ("and", "or", "color", "shape"):
        for L_c in range(0, 41):
            for S_c in [x / 100 for x in range(5, 100, 2)]:
                far = sum(judged(r, rule, L_c, S_c) for r in same) / max(len(same), 1)
                mr = sum(not judged(r, rule, L_c, S_c) for r in diff) / max(len(diff), 1)
                score = 1.5 * far + mr
                if best is None or score < best[0] - 1e-9:
                    best = (score, rule, L_c, S_c, far, mr)
    _, rule_n, L_n, S_n, far, mr = best
    print(f"\nBest on your photos: PHOTO_RULE={rule_n}  PHOTO_HAMMING_LIMIT={L_n}  PHOTO_COLOR_MIN_SIM={S_n}")
    print(f"  -> false alarms {far:.0%}, missed fraud {mr:.0%}")
    if far > 0.15 or mr > 0.25:
        print("  NOTE: same-lot and different-lot photos overlap a lot. Take photos with similar framing, background and light,\n"
              "        and add more photos. Photo matching alone cannot catch everything; the weight check helps too.")
    print("\nSet them where you run the server (Render: Environment tab):")
    print(f"  export PHOTO_RULE={rule_n}\n  export PHOTO_HAMMING_LIMIT={L_n}\n  export PHOTO_COLOR_MIN_SIM={S_n}\n")
    print("Small samples (<20 photos) give rough guidance only. Re-run when you have more.")


if __name__ == "__main__":
    main()
