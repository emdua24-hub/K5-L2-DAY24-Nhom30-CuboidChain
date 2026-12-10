"""Ap cac sua K2 (Huong) len task L3 cua Tung.

Chay tu thu muc goc repo Day 24, cung moi truong Python co cvat-sdk:
    python chuyen-k1/apply_L3_K2.py --host http://localhost:8080 --user TEN_DANG_NHAP --task ID_TASK_L3
Mac dinh chi CHAY THU (khong ghi gi). Kiem tra danh sach in ra, roi them --apply de ghi that.
Truoc khi ghi, script luu ban sao toan bo nhan vao backup_L3_<gio>.json.

Cac sua (doi chieu point cloud va anh camera, bat dau tu trang thai sau K1 cua Viet):
  THEM Car s04f26 (pre-label 4647, 16,6 m, 93 diem): xe bac canh xe da co hop 4639, cam06 thay ro -> E5 nang.
  THEM Car s04f26 (pre-label 4648, 45,8 m, 118 diem): xe o vach qua duong, cam09 thay ro -> E5 chinh.
  THEM Car s04f26 (pre-label 4649, 40,4 m, 68 diem): xe sau dai phan cach tren duong cao, cam05 -> E5 chinh.
"""
import argparse
import getpass
import json
import os
import time
from pathlib import Path

from cvat_sdk import make_client, models
from cvat_sdk.core.proxies.annotations import AnnotationUpdateAction as A

# id: (frame, lop hien tai, thay doi). set = gan gia tri moi (x y z l w h); occluded = bat/tat co
FIXES = {}
# hop them: (frame, lop, x, y, z, l, w, h, yaw) lay tu pre-label r0_L3.csv
ADDS = [
    ("s04f26", "Car", 15.9146, -4.6278, -1.3026, 3.932, 1.7111, 1.4665, 1.5376),
    ("s04f26", "Car", -19.608, 41.4147, -0.4835, 4.4641, 1.8431, 1.614, 3.128),
    ("s04f26", "Car", 39.4521, 8.8269, 0.943, 3.8516, 1.7925, 1.6666, 6.1661),
]
IDX = {"x": 0, "y": 1, "z": 2, "l": 6, "w": 7, "h": 8}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", required=True)
    ap.add_argument("--user", required=True)
    ap.add_argument("--task", type=int, required=True)
    ap.add_argument("--apply", action="store_true", help="ghi that len CVAT (mac dinh chi chay thu)")
    args = ap.parse_args()
    secret = os.environ.get("CVAT_PASSWORD") or getpass.getpass("Mat khau CVAT: ")
    with make_client(args.host, credentials=(args.user, secret)) as client:
        task = client.tasks.retrieve(args.task)
        ann = task.get_annotations()
        frames = [Path(f.name).stem.removesuffix("_pcd") for f in task.get_meta().frames]
        labels = {lab.id: lab.name for lab in task.get_labels()}
        label_id = {v: k for k, v in labels.items()}
        shapes = {s.id: s for s in ann.shapes}
        upd, new, skipped = [], [], []
        for sid, (frame, cls, change) in FIXES.items():
            s = shapes.get(sid)
            if s is None:
                skipped.append(f"{sid}: khong con trong task"); continue
            if frames[s.frame] != frame or labels[s.label_id] != cls:
                skipped.append(f"{sid}: frame/lop da doi ({frames[s.frame]}, {labels[s.label_id]})"); continue
            p = list(s.points)
            for k, v in change.get("set", {}).items():
                p[IDX[k]] = v
            p[3] = p[4] = 0.0  # cuboid thang dung
            occ = change.get("occluded", s.occluded)
            upd.append(models.LabeledShapeRequest(
                id=s.id, type=s.type, frame=s.frame, label_id=s.label_id, points=p, occluded=occ,
                outside=s.outside, z_order=s.z_order, rotation=s.rotation, group=s.group, source=s.source,
                attributes=[models.AttributeValRequest(spec_id=a.spec_id, value=a.value) for a in s.attributes]))
            print(f"SUA   {sid} {frame} {cls}: {change}")
        for frame, cls, x, y, z, l, w, h, yaw in ADDS:
            if frame not in frames or cls not in label_id:
                skipped.append(f"them {cls} {frame}: task khong co frame/nhan"); continue
            pts = [x, y, z, 0.0, 0.0, yaw, l, w, h] + [0.0] * 7
            new.append(models.LabeledShapeRequest(type="cuboid", frame=frames.index(frame),
                                                  label_id=label_id[cls], points=pts, occluded=False))
            print(f"THEM  {frame} {cls} x={x} y={y} l={l} w={w} h={h}")
        for msg in skipped:
            print("BO QUA", msg)
        if not args.apply:
            print(f"\nCHAY THU: se sua {len(upd)}, them {len(new)}, bo qua {len(skipped)}. Them --apply de ghi that.")
            return
        backup = Path(f"backup_L3_{time.strftime('%Y%m%d_%H%M%S')}.json")
        backup.write_text(json.dumps(ann.to_dict(), default=str), encoding="utf-8")
        if upd:
            task.update_annotations(models.PatchedLabeledDataRequest(shapes=upd), action=A.UPDATE)
        if new:
            task.update_annotations(models.PatchedLabeledDataRequest(shapes=new), action=A.CREATE)
        print(f"\nDA GHI: sua {len(upd)}, them {len(new)}. Ban sao: {backup}")


if __name__ == "__main__":
    main()
