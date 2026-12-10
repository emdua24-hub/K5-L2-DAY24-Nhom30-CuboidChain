"""Ap cac sua K1 (Huong) len task L4 cua Viet.

Chay tu thu muc goc repo Day 24, cung moi truong Python co cvat-sdk:
    python apply_L4_K1.py --host http://localhost:8080 --user TEN_DANG_NHAP --task ID_TASK_L4
Mac dinh chi CHAY THU (khong ghi gi). Kiem tra danh sach in ra, roi them --apply de ghi that.
Truoc khi ghi, script luu ban sao toan bo nhan vao backup_L4_<gio>.json.
Hop nao khong con khop frame/lop voi r1_L4_T.csv se bi BO QUA va bao ra.

Cac sua (doi chieu point cloud va anh camera):
  THEM 1 Car o s05f09 (pre-label 4237, cach 26,3 m, 131 diem): xe do do giua hai xe da co hop -> E5 nang.
  SUA  4317 Truck s05f09: rong 3,43 m > 2,6 m + 15%, camera thay hop rong hon thung xe -> w = 2,55 (E3).
  SUA  4189 Car s05f00: xe sau hang rao cay, chi thay phan noc -> bat occluded (E8).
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
FIXES = {
    4317: ("s05f09", "Truck", {"set": {"w": 2.55}}),
    4189: ("s05f00", "Car", {"occluded": True}),
}
# hop them: (frame, lop, x, y, z, l, w, h, yaw) lay tu pre-label r0_L4.csv id 4237
ADDS = [
    ("s05f09", "Car", 5.9297, 25.6541, -0.8361, 4.149, 1.7913, 1.4993, 1.5418),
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
        backup = Path(f"backup_L4_{time.strftime('%Y%m%d_%H%M%S')}.json")
        backup.write_text(json.dumps(ann.to_dict(), default=str), encoding="utf-8")
        if upd:
            task.update_annotations(models.PatchedLabeledDataRequest(shapes=upd), action=A.UPDATE)
        if new:
            task.update_annotations(models.PatchedLabeledDataRequest(shapes=new), action=A.CREATE)
        print(f"\nDA GHI: sua {len(upd)}, them {len(new)}. Ban sao: {backup}")


if __name__ == "__main__":
    main()
