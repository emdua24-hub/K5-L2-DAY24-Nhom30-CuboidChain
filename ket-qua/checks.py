"""Flag cuboids for review using a local VF point cloud and a snapshot CSV.

Nhom 30 · Day 24 · Sprint script (7 rules mapped to ket-qua/guideline_v0.md):
- R_DAY            (E2)  [R-N30-04]: bottom deviates from local ground > 0.30 m
- R_SIZE           (E3)  [R-N30-06]: l/w/h outside Table 4.3 +/- 15%
- R_PTS            (E6)  [R-N30-02]: fewer than 5 LiDAR points inside box
- R_CENTER         (E7)  [R-N30-06]: point-cloud centroid offset from box center
- R_CLASS_BOUNDARY (E4)  [R-N30-05]/[R-N30-07]: class/size boundary mismatch
- R_OVERLAP        (E6)  [R-N30-02]: heavy BEV overlap (IoU > 0.30) with neighbor
- R_YAW_PCA        (E1)  [R-N30-03]: vehicle yaw deviates > 30 deg from PCA axis
"""

import argparse
import csv
import json
import math
from pathlib import Path
import re
import sys

import numpy as np

FIELDS = "frame,id,class,x,y,z,l,w,h,yaw,occluded".split(",")
SIZES = {
    "Car": ((3.8, 5.3), (1.7, 2.1), (1.4, 2.1)),
    "Truck": ((2.0, 16.0), (1.5, 2.6), (0.8, 4.1)),
    "Bus": ((10.0, 18.5), (2.5, 3.1), (3.0, 3.5)),
    "Cyclist": ((1.6, 3.5), (0.5, 1.5), (1.4, 2.0)),
    "Pedestrian": ((0.3, 0.9), (0.3, 0.9), (0.9, 1.95)),
}


def _box_corners_bev(box):
    cx, cy = box["x"], box["y"]
    hl, hw = box["l"] / 2.0, box["w"] / 2.0
    c, s = math.cos(box["yaw"]), math.sin(box["yaw"])
    local = ((hl, hw), (-hl, hw), (-hl, -hw), (hl, -hw))
    return [(cx + c * u - s * v, cy + s * u + c * v) for u, v in local]


def _polygon_area(poly):
    if len(poly) < 3:
        return 0.0
    area = 0.0
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        area += x1 * y2 - x2 * y1
    return abs(area) * 0.5


def _clip_polygon(subject, clip):
    def inside(p, a, b):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0.0

    def intersect(p1, p2, a, b):
        dx1, dy1 = p2[0] - p1[0], p2[1] - p1[1]
        dx2, dy2 = b[0] - a[0], b[1] - a[1]
        denom = dx1 * dy2 - dy1 * dx2
        if abs(denom) < 1e-12:
            return p2
        t = ((a[0] - p1[0]) * dy2 - (a[1] - p1[1]) * dx2) / denom
        return (p1[0] + t * dx1, p1[1] + t * dy1)

    output = list(subject)
    for i in range(len(clip)):
        if not output:
            return []
        a = clip[i]
        b = clip[(i + 1) % len(clip)]
        inp = output
        output = []
        s = inp[-1]
        for e in inp:
            if inside(e, a, b):
                if not inside(s, a, b):
                    output.append(intersect(s, e, a, b))
                output.append(e)
            elif inside(s, a, b):
                output.append(intersect(s, e, a, b))
            s = e
    return output


def bev_iou(box_a, box_b):
    poly_a = _box_corners_bev(box_a)
    poly_b = _box_corners_bev(box_b)
    inter = _polygon_area(_clip_polygon(poly_a, poly_b))
    if inter <= 0.0:
        return 0.0
    union = box_a["l"] * box_a["w"] + box_b["l"] * box_b["w"] - inter
    return inter / union if union > 0.0 else 0.0


class Context:
    def __init__(self, points, boxes):
        self.points = points
        self.boxes = boxes

    def footprint(self, box):
        dx = self.points[:, 0] - box["x"]
        dy = self.points[:, 1] - box["y"]
        c, s = math.cos(box["yaw"]), math.sin(box["yaw"])
        return abs(c * dx + s * dy), abs(-s * dx + c * dy)

    def points_in_box(self, box):
        u, v = self.footprint(box)
        z = self.points[:, 2]
        return self.points[(u <= box["l"] / 2) & (v <= box["w"] / 2)
                           & (abs(z - box["z"]) <= box["h"] / 2)]

    def ground_z(self, box):
        u, v = self.footprint(box)
        l, w = box["l"] / 2, box["w"] / 2
        z = self.points[(u <= l + 4) & (v <= w + 4) & ((u > l) | (v > w)), 2]
        if len(z) < 12:
            return None
        ground = float(np.percentile(z, 5))
        if np.count_nonzero((z >= ground - 0.1) & (z <= ground + 0.15)) < 12:
            return None
        return ground

    def size_range(self, cls):
        return tuple((low * 0.85, high * 1.15) for low, high in SIZES[cls])

    def neighbors(self, box, radius):
        return [other for other in self.boxes if other["id"] != box["id"]
                and math.hypot(other["x"] - box["x"], other["y"] - box["y"]) <= radius]


def rule_day(box, ctx):
    ground = ctx.ground_z(box)
    bottom = box["z"] - box["h"] / 2
    return ["E2"] if ground is not None and abs(bottom - ground) > 0.3 else []


def rule_size(box, ctx):
    bounds = ctx.size_range(box["cls"])
    return ["E3"] if any(not low <= box[axis] <= high
                          for axis, (low, high) in zip(("l", "w", "h"), bounds)) else []


def rule_pts(box, ctx):
    # Few points are a reason to inspect E6, including when a real object is occluded.
    return ["E6"] if len(ctx.points_in_box(box)) < 5 else []


def rule_center(box, ctx):
    """[R-N30-06] Flag E7 when point-cloud midpoint shifts far from box center."""
    pts = ctx.points_in_box(box)
    if len(pts) < 10:
        return []
    dx = pts[:, 0] - box["x"]
    dy = pts[:, 1] - box["y"]
    c, s = math.cos(box["yaw"]), math.sin(box["yaw"])
    u = c * dx + s * dy
    v = -s * dx + c * dy
    u_mid = abs(0.5 * float(np.min(u) + np.max(u)))
    v_mid = abs(0.5 * float(np.min(v) + np.max(v)))
    u_span = float(np.max(u) - np.min(u))
    v_span = float(np.max(v) - np.min(v))
    # Only flag when points are clustered tightly off-center (avoid normal single-face LiDAR hits)
    u_shifted = u_mid > max(0.35, box["l"] * 0.38) and u_span < box["l"] * 0.35
    v_shifted = v_mid > max(0.35, box["w"] * 0.38) and v_span < box["w"] * 0.35
    return ["E7"] if (u_shifted or v_shifted) else []


def rule_class_boundary(box, ctx):
    """[R-N30-05]/[R-N30-07] Flag E4 when dimensions cross class boundaries."""
    cls, l, w, h = box["cls"], box["l"], box["w"], box["h"]
    if cls == "Car" and (l > 5.3 or h > 2.1):
        return ["E4"]
    if cls == "Bus" and l < 10.0:
        return ["E4"]
    if cls == "Pedestrian" and (l > 1.2 or w > 1.2):
        return ["E4"]
    if cls == "Cyclist" and l < 1.2 and w < 0.5:
        return ["E4"]
    return []


def rule_overlap(box, ctx):
    """[R-N30-02] Flag E6 when two boxes overlap heavily in BEV and Z."""
    radius = max(box["l"], box["w"]) + 5.0
    for other in ctx.neighbors(box, radius):
        z_gap = abs(box["z"] - other["z"])
        if z_gap >= 0.5 * (box["h"] + other["h"]):
            continue
        if bev_iou(box, other) > 0.30:
            return ["E6"]
    return []


def rule_yaw_pca(box, ctx):
    """[R-N30-03] Flag E1 when elongated vehicle yaw deviates > 30 deg from PCA axis."""
    if box["cls"] not in {"Car", "Truck", "Bus"}:
        return []
    pts = ctx.points_in_box(box)
    if len(pts) < 30:
        return []
    xy = pts[:, :2] - np.mean(pts[:, :2], axis=0)
    cov = (xy.T @ xy) / len(xy)
    eigvals, eigvecs = np.linalg.eigh(cov)
    if eigvals[0] <= 1e-6 or (eigvals[1] / eigvals[0]) < 5.0:
        return []
    major = eigvecs[:, 1]
    pca_yaw = math.atan2(float(major[1]), float(major[0]))
    diff = abs((box["yaw"] - pca_yaw + math.pi / 2) % math.pi - math.pi / 2)
    return ["E1"] if diff > math.radians(30.0) else []


def load_snapshot(path):
    boxes = {}
    seen = set()
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not set(FIELDS) <= set(reader.fieldnames or ()):
            raise ValueError(f"{path}: thiếu cột snapshot")
        for row in reader:
            f, ident = row["frame"], row["id"]
            key = f, ident
            box = {k: float(row[k]) for k in ("x", "y", "z", "l", "w", "h", "yaw")}
            if (key in seen or not ident or row["class"] not in SIZES
                    or not all(map(math.isfinite, box.values()))
                    or min(box["l"], box["w"], box["h"]) <= 0
                    or row["occluded"] not in {"0", "1"}):
                raise ValueError(f"{path}:{reader.line_num}: hộp không hợp lệ hoặc trùng ID")
            seen.add(key)
            if math.hypot(box["x"], box["y"]) <= 50:
                boxes.setdefault(f, []).append(dict(box, frame=f, id=ident, cls=row["class"],
                                                    occluded=row["occluded"] == "1"))
    return boxes


def load_points(data_dir, frame):
    match = re.fullmatch(r"s(\d{2})f(\d{2})", frame)
    if match is None:
        raise ValueError(f"Frame không hợp lệ: {frame}")
    seq, idx = match.groups()
    files = sorted((data_dir / f"sequence_{seq}" / "lidar").glob("*.bin"))
    if int(idx) >= len(files):
        raise ValueError(f"Không tìm thấy BIN VF cho {frame}")
    path = files[int(idx)]
    if not path.stat().st_size or path.stat().st_size % 16:
        raise ValueError(f"{path}: kích thước BIN không hợp lệ")
    return np.fromfile(path, dtype="<f4").reshape(-1, 4)


def compare_flags(flags, boxes, audit):
    """Quick check on one snapshot. Only meaningful when the audit errors still exist in it;
    on a K2 snapshot they were already fixed, so recall would be near zero by construction."""
    comparable = {(box["frame"], box["id"]) for frame in boxes.values() for box in frame}
    with audit.open(newline="", encoding="utf-8-sig") as handle:
        rows = csv.DictReader(handle)
        if not {"frame", "box_id", "ma_loi"} <= set(rows.fieldnames or ()):
            raise ValueError("Nhật ký thiếu frame, box_id hoặc ma_loi")
        keys = {(r["frame"], r["box_id"], r["ma_loi"]) for r in rows if r["ma_loi"]}
    observed = {key for key in keys if key[:2] in comparable}
    raised = {(f, ident, code) for f, ident, code, _ in flags}
    hits = len(observed & raised)
    return {"khop": hits, "audit_so_duoc": len(observed), "audit_ngoai_mau": len(keys - observed),
            "co_duy_nhat": len(raised), "recall": hits / len(observed) if observed else None,
            "precision": hits / len(raised) if raised else None}


def write_flags(handle, flags):
    writer = csv.writer(handle, lineterminator="\n")
    writer.writerow(("frame", "box_id", "ma_loi", "luat"))
    writer.writerows(flags)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--data-vf", type=Path, required=True)
    parser.add_argument("--audit", type=Path,
                        help="Chỉ để thử nhanh trên MỘT snapshot chưa sửa. Recall/precision cho báo cáo: "
                             "dùng scripts/script_eval.py (chạy trên snapshot T và K1, không phải K2)")
    parser.add_argument("--out", type=Path, help="Ghi cờ CSV UTF-8 trực tiếp vào tệp")
    args = parser.parse_args()
    rules = [(f"R_{name[5:].upper()}", rule) for name, rule in globals().items()
             if name.startswith("rule_") and callable(rule)]
    try:
        boxes = load_snapshot(args.snapshot)
        flags = []
        for frame, rows in boxes.items():
            ctx = Context(load_points(args.data_vf, frame), rows)
            for box in rows:
                for label, rule in rules:
                    flags.extend((frame, box["id"], code, label) for code in rule(box, ctx))
        summary = {"cuboid": sum(map(len, boxes.values())), "co": len(flags)}
        if args.audit:
            summary.update(compare_flags(flags, boxes, args.audit))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")
    if args.out:
        with args.out.open("w", encoding="utf-8", newline="") as handle:
            write_flags(handle, flags)
    else:
        write_flags(sys.stdout, flags)
    print(json.dumps(summary, ensure_ascii=False), file=sys.stderr)


if __name__ == "__main__":
    main()
