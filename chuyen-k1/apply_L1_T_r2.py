"""Vong 2 · tac gia Huong sua L1 theo guideline v1 (task 30, may Huong).

Chay tu thu muc goc repo Day 24:
    python chuyen-k1/apply_L1_T_r2.py --host http://localhost:8080 --user TEN_DANG_NHAP --task 30
Mac dinh chi CHAY THU. Them --apply de ghi that. Truoc khi ghi, luu ban sao vao backup_L1r2_<gio>.json.
Hop khong con khop frame/lop voi r1_L1_K2.csv se bi BO QUA va bao ra.

Sua (doi chieu point cloud va anh camera):
  XOA 14 hop co tam ngoai 50 m (DX-06).
  BAT occluded 8 hop bi hop gan hon che >= 26% goc nhin tu xe thu, camera xac nhan (R-N30-01).
  DOI LOP 6319 Car -> Truck: van cao 2,28 m > 2,1 m (DX-05).
  DOI LOP 6327, 6328 Cyclist -> Pedestrian: camera thay nguoi di bo tren dai phan cach, khong co xe (R-N30-07); 6327 dai 1,24 -> 0,70 m.
  HA 6283 0,20 m: diem mat duong ngay duoi xe o -2,00 m, day hop -1,80 m (DX-03).
  DAT z 6264 = -0.4457, 6272 = -0.5859: giu gia tri da tra lai o r1_L1_K2 (47d470c) de CVAT khop snapshot.
"""
import argparse
import getpass
import json
import os
import time
from pathlib import Path

from cvat_sdk import make_client, models
from cvat_sdk.core.proxies.annotations import AnnotationUpdateAction as A

DELETE = {6310: "s02f08", 6316: "s02f54", 6318: "s02f54", 6329: "s03f22", 6333: "s03f22", 6334: "s03f22",
          6335: "s03f22", 6336: "s03f22", 6337: "s03f22", 6338: "s03f22", 6339: "s03f22", 6346: "s03f22",
          6347: "s03f22", 6348: "s03f22"}
# id: (frame, lop hien tai, thay doi)
FIXES = {
    6209: ("s01f57", "Car", {"occluded": True}),
    6212: ("s01f57", "Car", {"occluded": True}),
    6297: ("s02f08", "Cyclist", {"occluded": True}),
    6298: ("s02f08", "Pedestrian", {"occluded": True}),
    6268: ("s03f10", "Car", {"occluded": True}),
    6286: ("s03f22", "Pedestrian", {"occluded": True}),
    6341: ("s03f22", "Car", {"occluded": True}),
    6328: ("s03f10", "Cyclist", {"occluded": True, "label": "Pedestrian"}),
    6327: ("s03f10", "Cyclist", {"label": "Pedestrian", "set": {"l": 0.70}}),
    6319: ("s02f54", "Car", {"label": "Truck"}),
    6283: ("s03f22", "Car", {"set": {"z": -1.1933}}),
    6264: ("s03f00", "Cyclist", {"set": {"z": -0.4457}}),
    6272: ("s03f10", "Car", {"set": {"z": -0.5859}}),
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
        backup = Path(f"backup_L1r2_{time.strftime('%Y%m%d_%H%M%S')}.json")
        backup.write_text(json.dumps(ann.to_dict(), default=str), encoding="utf-8")
        if upd:
            task.update_annotations(models.PatchedLabeledDataRequest(shapes=upd), action=A.UPDATE)
        if dele:
            task.update_annotations(models.PatchedLabeledDataRequest(shapes=dele), action=A.DELETE)
        print(f"\nDA GHI: sua {len(upd)}, xoa {len(dele)}. Ban sao: {backup}")


if __name__ == "__main__":
    main()
