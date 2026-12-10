"""Vong 2 · K2 (Huong) sua L4 cua Viet theo guideline v1.

Chay: python local/ipv4.py chuyen-k1/apply_L4_K2_r2.py --host http://localhost:8080 --user TEN --task ID_TASK_L4 [--apply]
(neu may khong bi loi IPv6 thi bo "local/ipv4.py"). Mac dinh chi CHAY THU.

Sua (doi chieu point cloud va anh camera):
  XOA 4 hop co tam ngoai 50 m (DX-06): 4313 (52,5 m), 4316 (68,9 m), 4321 (59,1 m), 4322 (50,8 m).
  XOA 4311 Pedestrian s02f26: hop o nha cho xe buyt, camera cam08 khong thay nguoi (E6).
  BAT occluded 8 xe bi xe gan hon che (R-N30-01, E8): 4287, 4139, 4243, 4119, 4188, 4221, 4229, 4318.
  Co R_DAY 4282, 4287, 4134, 4189: diem thap nhat ngay duoi xe lech day <= 0,13 m hoac khong thay mat dat (4189 sau hang rao cay) -> giu.
"""
import argparse
import getpass
import json
import os
import time
from pathlib import Path

from cvat_sdk import make_client, models
from cvat_sdk.core.proxies.annotations import AnnotationUpdateAction as A

DELETE = {4311: "s02f26", 4313: "s02f55", 4316: "s04f15", 4321: "s05f09", 4322: "s05f09"}
# id: (frame, lop hien tai, thay doi)
FIXES = {
    4287: ("s02f26", "Car", {"occluded": True}),
    4139: ("s02f55", "Car", {"occluded": True}),
    4243: ("s03f54", "Car", {"occluded": True}),
    4119: ("s04f15", "Car", {"occluded": True}),
    4188: ("s05f00", "Car", {"occluded": True}),
    4221: ("s05f09", "Car", {"occluded": True}),
    4229: ("s05f09", "Car", {"occluded": True}),
    4318: ("s05f09", "Car", {"occluded": True}),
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
        task_labels = task.get_labels()
        labels = {lab.id: lab.name for lab in task_labels}
        label_id = {v: k for k, v in labels.items()}
        spec_by_name = {lab.id: {a.name: a.id for a in lab.attributes} for lab in task_labels}
        spec_name = {a.id: a.name for lab in task_labels for a in lab.attributes}
        shapes = {s.id: s for s in ann.shapes}
        upd, dele, skipped = [], [], []
        for sid, frame in DELETE.items():
            s = shapes.get(sid)
            if s is None:
                skipped.append(f"{sid}: khong con trong task"); continue
            if frames[s.frame] != frame:
                skipped.append(f"{sid}: frame da doi ({frames[s.frame]})"); continue
            dele.append(models.LabeledShapeRequest(id=s.id, type=s.type, frame=s.frame,
                                                   label_id=s.label_id, points=list(s.points)))
            print(f"XOA   {sid} {frame} {labels[s.label_id]}")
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
            new_label = label_id[change["label"]] if "label" in change else s.label_id
            attrs = [models.AttributeValRequest(spec_id=spec_by_name[new_label][spec_name[a.spec_id]], value=a.value)
                     for a in s.attributes if spec_name.get(a.spec_id) in spec_by_name[new_label]]
            upd.append(models.LabeledShapeRequest(
                id=s.id, type=s.type, frame=s.frame, label_id=new_label, points=p,
                occluded=change.get("occluded", s.occluded), outside=s.outside, z_order=s.z_order,
                rotation=s.rotation, group=s.group, source=s.source, attributes=attrs))
            print(f"SUA   {sid} {frame} {cls}: {change}")
        for msg in skipped:
            print("BO QUA", msg)
        if not args.apply:
            print(f"\nCHAY THU: se sua {len(upd)}, xoa {len(dele)}, bo qua {len(skipped)}. Them --apply de ghi that.")
            return
        backup = Path(f"backup_L4K2r2_{time.strftime('%Y%m%d_%H%M%S')}.json")
        backup.write_text(json.dumps(ann.to_dict(), default=str), encoding="utf-8")
        if upd:
            task.update_annotations(models.PatchedLabeledDataRequest(shapes=upd), action=A.UPDATE)
        if dele:
            task.update_annotations(models.PatchedLabeledDataRequest(shapes=dele), action=A.DELETE)
        print(f"\nDA GHI: sua {len(upd)}, xoa {len(dele)}. Ban sao: {backup}")


if __name__ == "__main__":
    main()
