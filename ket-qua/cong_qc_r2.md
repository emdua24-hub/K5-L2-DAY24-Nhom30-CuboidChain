# Cổng QC vòng 2 · Nhom30

Trước khi chuyền mỗi lượt, chạy `ket-qua/checks.py` trên bản vừa lưu. Ghi số cờ, cờ đã xử lý và lý do giữ lại.

## L1 · lượt tác giả (Huong) · `r2_L1_T`

Lệnh: `python ket-qua/checks.py ket-qua/snapshots/r2_L1_T.csv --data-vf <Data-VF> --out ket-qua/flags_r2_L1_T.csv`

Bản trước khi sửa (`r1_L1_K2`, 120 hộp) → bản vòng 2 (106 hộp, xóa 14 hộp ngoài 50 m theo ĐX-06). Lần chạy đầu trên bản xuất từ CVAT: 7 cờ. Sửa 3 cờ (6283; 6279 và 6332 là sửa K2 vòng 1 có trong `r1_L1_K2` nhưng chưa áp lên CVAT). Lần chạy cuối: 4 cờ, giữ lại có lý do.

| Frame | id | Cờ | Xử lý | Lý do / số liệu |
| --- | --- | --- | --- | --- |
| s03f22 | 6283 | E2 R_DAY | Đã sửa: hạ 0,20 m | Điểm mặt đường ngay dưới xe ở −2,00 m, đáy hộp −1,80 m (ĐX-03) |
| s03f22 | 6279 | E2 R_DAY | Đã sửa: z = −1,28 | Theo K2 vòng 1; đáy −2,05 m, mặt đất vòng quanh −2,06 m |
| s03f22 | 6332 | E3 R_SIZE, E4 R_CLASS_BOUNDARY | Đã sửa: Car → Truck | Van 5,96 × 2,25 × 2,77 m (ĐX-05), theo K2 vòng 1 |
| s03f00 | 6264 | E2 R_DAY | Giữ | Mặt đất vòng quanh (−1,67 m) thấp hơn vùng ngay dưới xe; lần hạ 0,44 m ở K2 vòng 1 làm hộp chìm 0,74 m, đã trả lại (47d470c) |
| s03f10 | 6272 | E2 R_DAY | Giữ | Điểm thấp nhất trong hộp −1,38 m, đáy −1,36 m: đáy chạm điểm thật; mặt đất vòng quanh −1,98 m là vùng thấp bên cạnh |
| s03f22 | 6278 | E2 R_DAY | Giữ | Điểm thấp nhất ngay dưới xe −1,60 m, đáy −1,73 m: lệch 0,13 m ≤ 0,20 m; mặt đất vòng quanh −1,28 m là bó vỉa |
| s03f22 | 6288 | E3 R_SIZE | Giữ, `cho_phan_xu` | Cyclist dài 1,12 m < 1,36 m; camera thấy người, bị cột che phần xe, không đủ bằng chứng để đổi lớp hay kích thước |
