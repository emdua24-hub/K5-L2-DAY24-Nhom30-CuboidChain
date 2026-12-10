# Guideline v0 · Nhom30 · Day 24

Phạm vi: mọi vật trong bán kính ngang 50 m tính theo tâm hộp. Dùng cuboid **Shape**. Năm lớp cố định: **Car, Truck, Bus, Pedestrian, Cyclist**. Hệ trục VF: x sang trái, y ra sau, z hướng lên. Yaw tính từ +x, ngược chiều kim đồng hồ, đơn vị radian, chỉ về **đầu** vật.

Mỗi dòng audit phải ghi mã lỗi (E1–E8) và Rule ID bị vi phạm trong `ghi_chu`. Ca không đủ bằng chứng: ghi điều quan sát được, đánh dấu `cho_phan_xu` và không tự đổi quy tắc.

## Quy tắc

| Rule ID | Chủ đề | Quy tắc | Tiêu chí đo được | Mã lỗi khi vi phạm |
| --- | --- | --- | --- | --- |
| [R-N30-01] | Che khuất | Xét theo góc nhìn của xe thu dữ liệu (LiDAR, camera). Bật `occluded` khi vật bị **vật khác** (xe, người, cây, tường) che một phần. Không bật vì mặt khuất của chính vật, vì vật ở xa hoặc nằm ngoài vùng camera. Hộp vẫn bao trọn phần suy luận được. | Bật khi có vật chắn nằm giữa xe thu và vật (thấy ở Top là vùng bóng thiếu điểm sau vật chắn) **và** camera thấy vật khuất một phần. Không có vật chắn: tắt. Không rõ: `cho_phan_xu`. | E8 (sai cờ), E3 (hộp chỉ bao phần nhìn thấy) |
| [R-N30-02] | Thưa điểm | Vẽ hộp khi thấy được khoảng 15–20% thể tích cuboid trở lên. Ít hơn thì chỉ vẽ khi có đủ cơ sở suy luận (camera rõ, hình dạng nhận ra được). Xóa hộp không có vật thật (mặt đất, tường, cây). | Hộp < 5 điểm và camera không thấy vật: xóa. Vật trong 50 m có ≥ 5 điểm hoặc thấy rõ trên camera mà không có hộp: thêm. | E5 (thiếu vật), E6 (hộp ma) |
| [R-N30-03] | Hướng đầu xe | Mũi tên yaw chỉ về đầu vật. Xác định đầu/đuôi bằng camera: đèn pha, kính chắn gió, gương là đầu; đèn hậu, biển số sau là đuôi. Xe đứng yên không rõ đầu: theo chiều làn đường. Pedestrian: theo hướng mặt/hướng bước. | Lệch ≤ 30° so với hướng đúng là đạt. 30°–90° là lệch hướng. > 90° là ngược đầu. | E1 (chính nếu 30°–90°, nặng nếu > 90°) |
| [R-N30-04] | Đáy chạm đường | Đáy hộp (z − h/2) nằm trên hàng điểm mặt đường ngay dưới vật. Kiểm ở view Side. Sửa bằng cách hạ/nâng **cả hộp**, không kéo riêng cạnh đáy. | Khoảng hở hoặc phần chìm ≤ 0,20 m là đạt. > 0,20 m phải sửa. > 0,30 m ghi E2. | E2 |
| [R-N30-05] | Ranh giới Car/Truck | Sedan, hatchback, SUV, minivan, van chở người là **Car**. Bán tải (pickup, có thùng hở tách khỏi cabin), xe tải hộp, xe tải nặng, rơ-moóc là **Truck** (theo Bảng 4.3 Day 13). | Có thùng chở hàng tách khỏi cabin: Truck. Thân liền một khối chở người, dài ≤ 5,3 m và cao ≤ 2,1 m: Car. Bus khi dài ≥ 10 m và có cửa sổ khách dọc thân. | E4 |
| [R-N30-06] | Kích thước và tâm | Hộp ôm sát cụm điểm và thân vật trên camera. Hộp nhỏ: nới cạnh. Hộp lệch: dời cả hộp, giữ kích thước. | Mỗi chiều l, w, h trong khoảng Bảng 4.3 ± 15%. Tâm lệch cụm điểm ≤ 0,30 m. | E3, E7 |
| [R-N30-07] | Pedestrian/Cyclist | Người ngồi trên xe hai bánh và đang điều khiển: **Cyclist**, một hộp bao cả người và xe. Người đứng dưới đất dắt xe: **Pedestrian**. | Có chân chạm đất và không ngồi trên yên: Pedestrian. Chân hoặc tư thế bị che: `cho_phan_xu`. | E4 (mức nặng) |

## Bảng 4.3 · Kích thước tham chiếu (m)

| Lớp | Dài | Rộng | Cao |
| --- | --- | --- | --- |
| Car | 3,8–5,3 | 1,7–2,1 | 1,4–2,1 |
| Truck | 2,0–16,0 | 1,5–2,6 | 0,8–4,1 |
| Bus | 10,0–18,5 | 2,5–3,1 | 3,0–3,5 |
| Cyclist | 1,6–3,5 | 0,5–1,5 | 1,4–2,0 |
| Pedestrian | 0,3–0,9 | 0,3–0,9 | 0,9–1,95 |

## Mã lỗi đã chốt

Nhóm dùng nguyên E1–E8 theo mục 8.1 của hướng dẫn lab, chưa thêm mã riêng E9/E10.

| Mã | Lỗi | Mức |
| --- | --- | --- |
| E1 | Sai hướng: > 90° ngược đầu / 30°–90° lệch hướng | nặng / chính |
| E2 | Đáy lơ lửng hoặc chìm > 0,3 m | chính |
| E3 | Một chiều lệch > 15% so với vật hoặc ngoài Bảng 4.3 | chính |
| E4 | Sai lớp; Pedestrian ↔ Cyclist là nặng | nặng hoặc chính |
| E5 | Thiếu vật trong 50 m | nặng nếu ≤ 30 m, còn lại chính |
| E6 | Hộp ma | chính |
| E7 | Tâm lệch rõ khỏi cụm điểm (> 0,3 m) | chính |
| E8 | Cờ `occluded` sai | nhẹ |

Mọi thay đổi guideline đi qua `cr_form.csv`. Chỉ áp dụng đề xuất có `trang_thai = da_duyet`.

Sửa trước khi bắt đầu kiểm vòng 1: ĐX-01 (R-N30-01, R-N30-02: tách quy tắc 15–20% thể tích khỏi `occluded`), ĐX-02 (R-N30-05: bán tải là Truck). Cả hai để khớp guideline Day 13.
