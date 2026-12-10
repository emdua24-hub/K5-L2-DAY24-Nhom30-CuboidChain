# Báo cáo điểm yếu v1 · Nhóm Nhom30

> Bản v1 = v0 (vòng 1, giữ nguyên bên dưới) + kết quả vòng 2. Số liệu chốt khi đủ 12 snapshot `r2_L<n>_T/K1/K2` (commit `9bf79a9`).

Audit lead: Huynh. Nguồn: `audit_log_r1.csv` (50 dòng, 28 lỗi tìm thấy ở lượt 3), chạy `python scripts/audit_report.py ket-qua/audit_log_r1.csv --schedule ket-qua/schedule.csv --out ket-qua/audit_report_r1.json`. Số hộp tính theo snapshot `r1_L<n>_T`.

## Bảng 1 · Mã lỗi × tác giả

Theo `audit_report.py`, chỉ đếm lỗi do tác giả gây ra (`nguon_loi = T`; một hộp ghi trùng mã chỉ tính một lần). Cột "Lỗi PL giữ lại" là lỗi có sẵn từ pre-label mà tác giả không sửa (`nguon_loi = PL`).

| Tác giả (phần việc, số hộp) | E1 | E2 | E3 | E4 | E5 | E6 | E7 | E8 | Tổng T | T / 10 hộp | Lỗi PL giữ lại |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Huong (L1, 123) | 0 | 4 | 3 | 2 | 0 | 0 | 0 | 0 | **9** | 0,73 | 8 (E2 ×5, E6 ×3) |
| Huynh (L2, 81) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | **0** | 0,00 | 1 (E2 ×1) |
| Tung (L3, 59) | 1* | 0 | 0 | 0 | 3 | 0 | 0 | 0 | **4** | 0,68 | 4 (E2 ×3, E5 ×1) |
| Viet (L4, 86) | 0 | 2 | 1 | 0 | 1 | 0 | 0 | 8 | **12** | 1,40 | 13 (E2 ×3, E8 ×10) |

\* Dòng E1 xe tải 4693 đang bị tranh chấp, xem mục "Dòng audit cần xem lại".

## Bảng 2 · Lỗi bị bỏ lọt × người kiểm (K1 bỏ, K2 mới bắt)

| Người kiểm K1 (phần việc, số hộp) | E1 | E2 | E3 | E4 | E5 | E6 | E7 | E8 | Tổng bỏ lọt | Bỏ lọt / 10 hộp | Gây thêm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Huong (K1 L4, 86) | 0 | 5 | 0 | 0 | 0 | 0 | 0 | 17 | **22** | 2,56 | 0 |
| Huynh (K1 L1, 123) | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | **2** | 0,16 | 1 (6332: K1 đổi Bus → Car, đúng phải là Truck) |
| Viet (K1 L3, 59) | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | **3** | 0,51 | 1* (yaw 4693) |
| Tung (K1 L2, 81) | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | **1** | 0,12 | 0 |

## Dòng audit cần xem lại

Kiểm bằng point cloud (mặt đất đo hai cách: vòng quanh hộp và ngay dưới hộp; đếm điểm trong hộp trước và sau khi sửa):

| Dòng | Sửa đã làm | Kết quả kiểm | Đề nghị |
| --- | --- | --- | --- |
| L1 6264 E2 (K2 Tung) | hạ 0,44 m | Dưới xe không có điểm nào thấp hơn −0,94 m; sau khi hạ, đáy **chìm 0,74 m**, điểm trong hộp 73 → 61 | **Đã xử lý** (47d470c): trả z về −0,4457, rút dòng |
| L1 6272 E2 (K2 Tung) | hạ 0,62 m | Đáy **chìm 0,60 m**, điểm trong hộp 68 → 59 | **Đã xử lý** (47d470c): trả z về −0,5859, rút dòng |
| L3 4693 E1 (K1 Viet) | xoay yaw 4,755 → 6,239 | Hộp chứa 2578 điểm → **còn 10 điểm** | **Một phần** (2ccd1e5): `r1_L3_K1` đã trả yaw 4,7555, nhưng `r1_L3_K2` vẫn 6,239 và dòng audit E1 chưa rút |

Cả ba ca có chung nguyên nhân: sửa theo cờ của `checks.py` mà không mở point cloud xác minh. Cờ R_DAY chỉ đo mặt đất ở vòng quanh hộp, nên báo nhầm khi bên cạnh vật có vùng đất thấp hơn. Ở K2 L2, Viet cũng đề xuất hạ 4 hộp và xoay 1 hộp theo cùng cách; nhóm kiểm lại trước khi ghi nên đã rút, chỉ giữ 8984.

## Mỗi người một điểm yếu, một hành động

Chỉ số đề xuất theo số liệu vòng 1; mỗi người xác nhận hoặc chọn lại trước 17:10.

| Thành viên | Điểm yếu (có số) | Hành động đo được ở vòng 2 | Chỉ số kiểm tra | Kết quả vòng 2 | Tỷ lệ đạt mục tiêu |
| --- | --- | --- | --- | --- | --- |
| Huong | Là K1 L4, bỏ lọt 22 lỗi K2 mới bắt: 17 cờ `occluded` (E8) và 5 đáy lệch > 0,30 m (E2) | Ở lượt kiểm, với mỗi frame: xét xe bị xe gần hơn che để bật `occluded`, và kiểm đáy ở view Side | Bỏ lọt sau lượt K1 / 10 hộp: vòng 1 = 22/86 = 2,56 → mục tiêu ≤ 1,00 (vòng 2: K1 L3) | 0/64 = **0,00** (K2 L3 không sửa hộp nào) | (0,00 − 2,56)/(1,00 − 2,56) = 1,64 → **1,00** |
| Huynh | Bỏ lọt 2 lỗi K2 mới bắt (6279 E2, 6332 E4) và gây thêm 1 (đổi 6332 sang Car khi xe dài 5,96 m, cao 2,77 m vượt ngưỡng Car) | Trước khi đổi lớp, so kích thước với ngưỡng R-N30-05; quét đáy mọi hộp bằng hai cách đo mặt đất trước khi chuyền | Lỗi bỏ lọt sau lượt K1 của Huynh (bảng 2) / 10 hộp: vòng 1 = 2/123 = 0,16 → mục tiêu ≤ 0,10 (vòng 2: K1 L4) | 9/87 = **1,03** (K1 L4: 8 E8, 1 E6) | (1,03 − 0,16)/(0,10 − 0,16) < 0 → **0** |
| Tung | Sửa theo cờ R_DAY mà không xác minh: 2/4 sửa ở K2 L1 làm hộp chìm 0,60–0,74 m | Mọi sửa đáy phải đối chiếu mặt đất ngay dưới hộp và đếm điểm trong hộp trước/sau | Sửa sai / tổng sửa: vòng 1 = 2/4 → mục tiêu 0 | 0/17 sửa bị lượt sau sửa lại (T L3: 16 bật `occluded`, xóa 4708 ngoài 50 m; K1 L1 và K2 L2: 0 sửa) | (0 − 0,5)/(0 − 0,5) = **1,00** |
| Viet | Là tác giả L4: 8/12 lỗi tác giả là E8 (`occluded` để 0 khi xe bị che); khi kiểm, 6/10 sửa đề xuất làm hộp sai thêm (yaw 4693, 5 đề xuất K2 L2) | Bật `occluded` theo R-N30-01 khi vẽ; kiểm số điểm trong hộp trước/sau mỗi sửa | Lỗi tác giả / 10 hộp: vòng 1 = 12/86 = 1,40 → mục tiêu ≤ 0,60 | 9/87 = **1,03** (L4: 8 E8, 1 E6) | (1,03 − 1,40)/(0,60 − 1,40) = **0,46** |

## Lỗi lặp lại cả nhóm → đề xuất đổi quy tắc đã gửi

| Mã lỗi | Số lần | Quy tắc gây ra | Mã đề xuất đổi quy tắc |
| --- | --- | --- | --- |
| E2 | 18 dòng (L1 ×9, L2 ×1, L3 ×3, L4 ×5); thêm 2 sửa đáy sai ở K2 L1 và 4 đề xuất sai ở K2 L2 | R-N30-04 chưa nói rõ mặt đất phải lấy ngay dưới vật; cờ R_DAY đo vòng quanh | Gửi Huong (guideline owner) |
| E4 | 3 dòng (L1: 6320, 6332 hai lần) | R-N30-05: van chở người dài > 5,3 m hoặc cao > 2,1 m bị hiểu nhầm là Car | Gửi Huong |
| E8 | 18 dòng (L4); toàn bộ hộp L2 cũng để `occluded = 0` | R-N30-01 (sau ĐX-01) chưa có cách kiểm nhanh | Gửi Huong |

## Kết quả vòng 2

Nguồn: `audit_log_r2.csv` (14 dòng), chạy `python scripts/audit_report.py ket-qua/audit_log_r2.csv --schedule ket-qua/schedule_r2.csv`. Vòng 2 giữ tác giả và frame, đổi K1/K2 (`schedule_r2.csv`); áp guideline v1 (ĐX-01…ĐX-06 đã duyệt). Số hộp theo `r2_L<n>_T`.

### Bảng 3 · Mã lỗi × tác giả (vòng 2, `nguon_loi = T`)

| Tác giả (phần việc, số hộp) | E1 | E2 | E3 | E4 | E5 | E6 | E7 | E8 | Tổng T | T / 10 hộp | Vòng 1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Huong (L1, 106) | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | **1** | 0,09 | 0,73 |
| Huynh (L2, 81) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | **0** | 0,00 | 0,00 |
| Tung (L3, 64) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | **3** | 0,47 | 0,68 |
| Viet (L4, 87) | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 8 | **9** | 1,03 | 1,40 |

### Bảng 4 · Lỗi bị bỏ lọt × người kiểm K1 (vòng 2)

| Người kiểm K1 (phần việc, số hộp) | E3 | E6 | E8 | Tổng bỏ lọt | Bỏ lọt / 10 hộp | Vòng 1 |
| --- | --- | --- | --- | --- | --- | --- |
| Huynh (K1 L4, 87) | 0 | 1 | 8 | **9** | 1,03 | 0,16 (K1 L1) |
| Tung (K1 L1, 106) | 1 | 0 | 1 | **2** | 0,19 | 0,12 (K1 L2) |
| Viet (K1 L2, 81) | 0 | 0 | 0 | **0** | 0,00 | 0,51 (K1 L3) |
| Huong (K1 L3, 64) | 0 | 0 | 0 | **0** | 0,00 | 2,56 (K1 L4) |

Ghi chú: Huong xóa 4 hộp ngoài 50 m ở K2 L4 theo ĐX-06 nhưng không ghi audit, vì ĐX-06 được duyệt sau khi K1 L4 đã xuất `r2_L4_K1`.

### Ba kết luận có số

1. **E2 giảm từ 18 dòng (vòng 1) xuống 0 dòng (vòng 2)**, và không còn sửa đáy nào bị làm sai. Sau ĐX-03 (đo mặt đất ngay dưới vật, chỉ sửa khi hai cách đo cùng lệch > 0,20 m), các cờ R_DAY nhầm (6264, 6272, 6278, 8934, 8963, 8998, 9002) đều được giữ có lý do thay vì hạ hộp.
2. **E8 thành lỗi chính của vòng 2: 12/14 dòng.** Xe bị che 20–56% vẫn để `occluded = 0`. Nguyên nhân ở K1 L4: dùng ngưỡng "bị che ≥ 60% góc nhìn" để quét, trong khi R-N30-01 yêu cầu bật khi bị che **một phần**. Ở K2 L1, quét lại với ngưỡng ≥ 20% thì bắt được 6229.
3. **Chỉ số cá nhân:** Tung đạt 1,00 (0/17 sửa sai), Viet đạt 0,46 (lỗi tác giả 1,40 → 1,03 / 10 hộp), Huong đạt 1,00 (bỏ lọt K1 2,56 → 0,00 / 10 hộp), Huynh 0 (bỏ lọt 0,16 → 1,03 / 10 hộp, toàn bộ do E8 và 1 hộp ma). Trung bình nhóm: (1,00 + 1,00 + 0,46 + 0)/4 = 0,615 → điểm cải thiện 7 × 0,615 ≈ **4,3/7**.

## Lưu ý

Báo cáo này là phản hồi nghề nghiệp, không dùng để xếp hạng.
