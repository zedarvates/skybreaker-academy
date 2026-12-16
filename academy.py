"""Learn and test a declarative calculator routine on generated images only."""
import argparse
from datetime import datetime, timezone
import json
import random

import cv2
import numpy as np

cv2.setNumThreads(1)
KEYS = "7894561230x="
TRAIN = [(6, 3), (6, 4), (7, 8), (2, 9), (1, 5), (0, 6)]
FIELDS = ("left", "right")


def board(order=KEYS, scale=1, dark=False, offset=0):
    """The renderer owns the hit boxes. The matcher receives only pixels."""
    image = np.full((396, 312), 235, np.uint8)
    boxes = []
    for i, label in enumerate(order):
        x, y = 16 + 94*(i % 3) + offset, 74 + 78*(i // 3)
        cv2.rectangle(image, (x, y), (x+80, y+64), 255, -1)
        size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 1.25, 2)[0]
        cv2.putText(image, label, (x+40-size[0]//2, y+32+size[1]//2),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.25, 12, 2, cv2.LINE_AA)
        boxes.append((label, tuple(round(v*scale) for v in (x, y, x+81, y+65))))
    image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
    return (255-image if dark else image), boxes


def hit(boxes, point):
    if point is None:
        return None
    x, y = point
    matches = [label for label, (l, t, r, b) in boxes if l <= x < r and t <= y < b]
    return matches[0] if len(matches) == 1 else None


def glyph(tile):
    ink = (tile < 128).astype(np.uint8)
    x, y, w, h = cv2.boundingRect(ink)
    if w < 3 or h < 3:
        return None
    return cv2.resize(ink[y:y+h, x:x+w].astype(np.float32), (32, 32),
                      interpolation=cv2.INTER_AREA)


def locate_keys(image, templates):
    normal = 255-image if image[0, 0] < 128 else image
    contours, _ = cv2.findContours((normal > 247).astype(np.uint8),
                                    cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    keys = {}
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        sample = glyph(normal[y:y+h, x:x+w])
        if sample is None:
            continue
        scores = sorted((float(np.mean(np.abs(ref-sample), axis=(1, 2)).min()), key)
                        for key, ref in templates.items())
        if len(scores) < 2 or scores[0][0] > .14 or scores[1][0]-scores[0][0] < .035:
            continue
        name = scores[0][1]
        keys[name] = None if name in keys else (x+w//2, y+h//2)
    return keys


def evaluate(trace):
    if len(trace) != 4 or trace[1] != "x" or trace[3] != "=":
        return None
    if trace[0] not in tuple("0123456789") or trace[2] not in tuple("0123456789"):
        return None
    return sum(int(trace[0]) for _ in range(int(trace[2])))


def infer(demos):
    if len(demos) < 2 or any(evaluate(trace) != a*b for a, b, trace in demos):
        raise ValueError("unverified demonstration")
    columns = list(zip(*(trace for _, _, trace in demos)))
    steps = []
    for column in columns:
        if len(set(column)) == 1:
            steps.append(column[0])
            continue
        names = [name for i, name in enumerate(FIELDS)
                 if tuple(str(row[i]) for row in demos) == column]
        if len(names) != 1:
            raise ValueError("ambiguous variable")
        steps.append(names[0])
    if set(steps) != {"left", "right", "x", "="}:
        raise ValueError("incomplete routine")
    return steps


def run(seed, teacher=None):
    rng = random.Random(seed)
    image, boxes = board()
    outcome = "off"
    proposal = None
    if teacher is not None:
        rgba = cv2.cvtColor(image, cv2.COLOR_GRAY2RGBA)
        prediction = teacher([rgba, rgba], [(20, 32)]*60, "Click the 6 button")
        point = prediction["x"], prediction["y"]
        if (prediction.get("autoAct") is False and prediction["gesture"] in ("move", "click")
                and prediction["status"] == "in_progress" and hit(boxes, point) == "6"):
            proposal, outcome = point, "accepted"
        else:
            outcome = "rejected"
    demos, templates = [], {}
    for a, b in TRAIN:
        trace = []
        for label in (str(a), "x", str(b), "="):
            l, t, r, bottom = dict(boxes)[label]
            point = proposal if label == "6" and proposal else ((l+r)//2, (t+bottom)//2)
            observed = hit(boxes, point)
            trace.append(observed)
            if observed not in templates:
                tile = image[t:bottom, l:r]
                # Subpixel offsets can change the width of a thin digit after resampling.
                variants = [glyph(tile)]
                for dx in range(4):
                    padded = cv2.copyMakeBorder(tile, 2, 2, dx, 4-dx, cv2.BORDER_REPLICATE)
                    variants.append(glyph(cv2.resize(padded, None, fx=1.25, fy=1.25)))
                templates[observed] = np.stack(variants)
        demos.append((a, b, trace))
    steps = infer(demos)
    cases = [(a, b) for a in range(10) for b in range(10) if (a, b) not in TRAIN]
    rng.shuffle(cases)
    passed = 0
    for i, (a, b) in enumerate(cases):
        image, boxes = board(rng.sample(KEYS, len(KEYS)), (1, 1.25, 1.5)[i % 3],
                             i % 2, rng.randrange(-8, 9))
        controls = locate_keys(image, templates)
        params = dict(left=str(a), right=str(b))
        trace = [hit(boxes, controls.get(params.get(s, s))) for s in steps]
        if trace == [str(a), "x", str(b), "="] and evaluate(trace) == a*b:
            passed += 1
    rejected = 0
    for key in "346x=":
        for replacement in (key, " "):
            altered = KEYS.replace("7", key) if replacement == key else KEYS.replace(key, " ")
            frame, _ = board(altered)
            rejected += locate_keys(frame, templates).get(key) is None
    return dict(schema=1, domain="synthetic-calculator", seed=seed, demonstrations=len(demos),
                tested=len(cases), passed=passed, rejected=rejected, negative=10, teacher=outcome,
                steps=steps, candidate=passed == len(cases) and rejected == 10, autoAct=False,
                finished=datetime.now(timezone.utc).isoformat(timespec="seconds"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    print(json.dumps(run(args.seed)))
