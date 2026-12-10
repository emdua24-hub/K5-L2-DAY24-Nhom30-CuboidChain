"""Ap cac sua K2 (Huynh) len task L4 cua Viet (sau khi da ap K1 cua Huong).

Chay tu thu muc goc repo Day 24, cung moi truong Python co cvat-sdk:
    python chuyen-k2/apply_L4_K2.py --host http://localhost:8080 --user TEN_DANG_NHAP --task ID_TASK_L4
Mac dinh chi CHAY THU (khong ghi gi). Kiem tra danh sach in ra, roi them --apply de ghi that.
Truoc khi ghi, script luu ban sao toan bo nhan vao backup_L4_K2_<gio>.json.
Hop nao khong con khop frame/lop voi r1_L4_K1.csv, hoac z da bi doi (da chay roi), se bi BO QUA.
=> Chay lai --apply lan 2 cung khong ha hop them lan nua.

Cac sua (doi chieu point cloud: mat dat do 2 cach - vong quanh hop va ngay duoi hop - deu khop):
  HA HOP (R-N30-04, day noi > 0,20 m):
    4223 s05f09 noi +0,31 | 4318 s05f09 noi +0,35 | 4224 s05f09 noi +0,27
    4185 s05f00 +0,24 | 4187 s05f00 +0,23 | 4184 s05f00 +0,21 | 4114 s04f15 +0,21
    4131 s04f15 noi +0,42 (vong quanh) / +0,23 (duoi hop)
  NANG HOP: 4121 s04f15 chim -0,21 | 4301 s02f26 Pedestrian chim -0,26/-0,54 | 4320 s05f09 Cyclist chim -0,56/-0,70
  BAT occluded (R-N30-01): hop bi xe gan hon che >= 60% goc nhin tu LiDAR.
"""
import argparse
import getpass
import json
import os
import time
from pathlib import Path

from cvat_sdk import make_client, models
from cvat_sdk.core.proxies.annotations import AnnotationUpdateAction as A

# id: (frame, lop, z trong r1_L4_K1.csv, thay doi)
FIXES = {
    4223: ("s05f09", "Car", None, {"dz": -0.31}),
    4318: ("s05f09", "Car", None, {"dz": -0.35}),
    4224: ("s05f09", "Car", None, {"dz": -0.27}),
    4185: ("s05f00", "Car", None, {"dz": -0.24}),
    4187: ("s05f00", "Car", None, {"dz": -0.23}),
    4184: ("s05f00", "Car", None, {"dz": -0.21}),
    4114: ("s04f15", "Car", None, {"dz": -0.21}),
    4121: ("s04f15", "Car", None, {"dz": +0.21, "occluded": True}),
    4131: ("s04f15", "Car", None, {"dz": -0.30, "occluded": True}),
    4301: ("s02f26", "Pedestrian", None, {"dz": +0.45}),
    4320: ("s05f09", "Cyclist", None, {"dz": +0.62}),
}
OCCLUDE = {  # id: (frame, lop) - bat occluded
    4282: ("s02f26", "Car"), 4164: ("s02f55", "Car"), 4174: ("s02f55", "Cyclist"),
    4249: ("s03f54", "Car"), 4258: ("s03f54", "Car"), 4259: ("s03f54", "Car"),
    4265: ("s03f54", "Car"), 4269: ("s03f54", "Car"), 4314: ("s03f54", "Bus"),
    4120: ("s04f15", "Car"), 4131: ("s04f15", "Car"), 4195: ("s05f00", "Car"),
    4230: ("s05f09", "Car"), 4238: ("s05f09", "Car"), 4240: ("s05f09", "Cyclist"),
    4242: ("s05f09", "Pedestrian"),
}
for _sid, (_f, _c) in OCCLUDE.items():
    FIXES.setdefault(_sid, (_f, _c, None, {})).__getitem__(3)["occluded"] = True


def load_k1_z():
    p = Path("ket-qua/snapshots/r1_L4_K1.csv")
    import csv
    return {int(r["id"]): float(r["z"]) for r in csv.DictReader(p.open(encoding="utf-8"))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", required=True)
    ap.add_argument("--user", required=True)
    ap.add_argument("--task", type=int, required=True)
    ap.add_argument("--apply", action="store_true", help="ghi that len CVAT (mac dinh chi chay thu)")
    args = ap.parse_args()
    k1z = load_k1_z()
    secret = os.environ.get("CVAT_PASSWORD") or getpass.getpass("Mat khau CVAT: ")
    with make_client(args.host, credentials=(args.user, secret)) as client:
        task = client.tasks.retrieve(args.task)
        ann = task.get_annotations()
        frames = [Path(f.name).stem.removesuffix("_pcd") for f in task.get_meta().frames]
        labels = {lab.id: lab.name for lab in task.get_labels()}
        shapes = {s.id: s for s in ann.shapes}
        upd, skipped = [], []
        for sid, (frame, cls, _, change) in FIXES.items():
            s = shapes.get(sid)
            if s is None:
                skipped.append(f"{sid}: khong con trong task"); continue
            if frames[s.frame] != frame or labels[s.label_id] != cls:
                skipped.append(f"{sid}: frame/lop da doi ({frames[s.frame]}, {labels[s.label_id]})"); continue
            p = list(s.points)
            change = dict(change)
            if "dz" in change and abs(p[2] - k1z.get(sid, p[2])) > 0.05:
                skipped.append(f"{sid}: z da khac r1_L4_K1 ({p[2]:.3f}), khong ha/nang nua")
                change.pop("dz")
            if "dz" in change:
                p[2] += change["dz"]
            occ = change.get("occluded", s.occluded)
            if "dz" not in change and occ == s.occluded:
                continue
            p[3] = p[4] = 0.0  # cuboid thang dung
            upd.append(models.LabeledShapeRequest(
                id=s.id, type=s.type, frame=s.frame, label_id=s.label_id, points=p, occluded=occ,
                outside=s.outside, z_order=s.z_order, rotation=s.rotation, group=s.group, source=s.source,
                attributes=[models.AttributeValRequest(spec_id=a.spec_id, value=a.value) for a in s.attributes]))
            print(f"SUA   {sid} {frame} {cls}: {change}")
        for msg in skipped:
            print("BO QUA", msg)
        if not args.apply:
            print(f"\nCHAY THU: se sua {len(upd)}, bo qua {len(skipped)}. Them --apply de ghi that.")
            return
        backup = Path(f"backup_L4_K2_{time.strftime('%Y%m%d_%H%M%S')}.json")
        backup.write_text(json.dumps(ann.to_dict(), default=str), encoding="utf-8")
        if upd:
            task.update_annotations(models.PatchedLabeledDataRequest(shapes=upd), action=A.UPDATE)
        print(f"\nDA GHI: sua {len(upd)}. Ban sao: {backup}")


if __name__ == "__main__":
    main()
