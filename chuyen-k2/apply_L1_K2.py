"""Ap cac sua K2 vong 2 (Huynh) len task L1 cua Huong (sau K1 vong 2 cua Tung).

Chay tu thu muc goc repo Day 24, cung moi truong Python co cvat-sdk:
    python chuyen-k2/apply_L1_K2.py --host http://localhost:8080 --user TEN_DANG_NHAP --task ID_TASK_L1
Mac dinh chi CHAY THU (khong ghi gi). Kiem tra danh sach in ra, roi them --apply de ghi that:
    python chuyen-k2/apply_L1_K2.py --host http://localhost:8080 --user TEN_DANG_NHAP --task ID_TASK_L1 --apply
Truoc khi ghi, script luu ban sao toan bo nhan vao backup_L1_K2_<gio>.json (de khoi phuc neu can).
Hop nao khac frame/lop, hoac l da khac gia tri trong r2_L1_K1 (da chay roi), se bi BO QUA.

Sua (doi chieu point cloud + anh camera):
  6288 Cyclist s03f22: dai 1,12 m < 1,6 m (Bang 4.3 Cyclist 1,6-3,5 m) -> l = 1,80 (E3, R-N30-06).
  Hop van giu tam (LiDAR: so diem trong hop 71 -> 76 khi noi dai).
  6229 Car s02f08: 82 diem, bi xe buyt 6314 che ~31% goc nhin tu LiDAR -> bat occluded (E8, R-N30-01).
"""
import argparse
import getpass
import json
import math
import os
import time
from pathlib import Path

from cvat_sdk import make_client, models
from cvat_sdk.core.proxies.annotations import AnnotationUpdateAction as A

# id: (frame, lop hien tai, x, y trong r1_L1_T.csv, thay doi)
# thay doi: dz = doi ca hop theo truc z (m); set = gan gia tri moi; label = doi lop; delete = xoa
FIXES = {
    6288: ("s03f22", "Cyclist", None, None, {"set": {"l": 1.80}, "expect_l": 1.1175}),
    6229: ("s02f08", "Car", None, None, {"occluded": True}),
}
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
        upd, dele, skipped = [], [], []
        for sid, (frame, cls, _, _, change) in FIXES.items():
            s = shapes.get(sid)
            if s is None:
                skipped.append(f"{sid}: khong con trong task"); continue
            if frames[s.frame] != frame or labels[s.label_id] != cls:
                skipped.append(f"{sid}: frame/lop da doi ({frames[s.frame]}, {labels[s.label_id]})"); continue
            if change.get("delete"):
                dele.append(models.LabeledShapeRequest(id=s.id, type=s.type, frame=s.frame,
                                                       label_id=s.label_id, points=list(s.points)))
                print(f"XOA   {sid} {frame} {cls}"); continue
            p = list(s.points)
            if "expect_l" in change and abs(p[6] - change["expect_l"]) > 0.02:
                skipped.append(f"{sid}: l hien tai {p[6]:.3f}, khac gia tri cu (da sua roi?)"); continue
            new_label = s.label_id
            if "dz" in change:
                p[2] += change["dz"]
            for k, v in change.get("set", {}).items():
                p[IDX[k]] = v
            if "label" in change:
                if change["label"] not in label_id:
                    skipped.append(f"{sid}: task khong co nhan {change['label']}"); continue
                new_label = label_id[change["label"]]
            p[3] = p[4] = 0.0  # cuboid thang dung
            upd.append(models.LabeledShapeRequest(
                id=s.id, type=s.type, frame=s.frame, label_id=new_label, points=p, occluded=change.get("occluded", s.occluded),
                outside=s.outside, z_order=s.z_order, rotation=s.rotation, group=s.group, source=s.source,
                attributes=[models.AttributeValRequest(spec_id=a.spec_id, value=a.value) for a in s.attributes]))
            print(f"SUA   {sid} {frame} {cls}: {change}")
        for msg in skipped:
            print("BO QUA", msg)
        if not args.apply:
            print(f"\nCHAY THU: se sua {len(upd)}, xoa {len(dele)}, bo qua {len(skipped)}. Them --apply de ghi that.")
            return
        backup = Path(f"backup_L1_K2_{time.strftime('%Y%m%d_%H%M%S')}.json")
        backup.write_text(json.dumps(ann.to_dict(), default=str), encoding="utf-8")
        if upd:
            task.update_annotations(models.PatchedLabeledDataRequest(shapes=upd), action=A.UPDATE)
        if dele:
            task.update_annotations(models.PatchedLabeledDataRequest(shapes=dele), action=A.DELETE)
        print(f"\nDA GHI: sua {len(upd)}, xoa {len(dele)}. Ban sao: {backup}")


if __name__ == "__main__":
    main()
