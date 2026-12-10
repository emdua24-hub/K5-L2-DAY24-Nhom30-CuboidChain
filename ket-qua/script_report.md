# Báo cáo Sprint Script · Nhom30 · Day 24

- **Phụ trách:** Đỗ Quang Tùng (`Tung`)
- **Script:** `ket-qua/checks.py` (7 luật `rule_*`, ≥ 6 luật theo yêu cầu)
- **Dữ liệu đo Vòng 1:** 8 snapshot (`r1_L1_T`, `r1_L1_K1`, `r1_L2_T`, `r1_L2_K1`, `r1_L3_T`, `r1_L3_K1`, `r1_L4_T`, `r1_L4_K1`), `ket-qua/audit_log_r1.csv`, `ket-qua/schedule.csv`, kết quả chi tiết tại `ket-qua/script_eval_r1.json` và `ket-qua/flags_eval_r1.csv`.

---

## 1. Danh sách 7 luật trong `ket-qua/checks.py`

| Luật | Mã lỗi | Rule ID | Nguồn | Tiêu chí kiểm tra |
| --- | --- | --- | --- | --- |
| `R_DAY` | `E2` | `[R-N30-04]` | Starter | `|z_bottom - ground_z| > 0,30 m` (nền LiDAR quanh hộp đủ ≥ 12 điểm) |
| `R_SIZE` | `E3` | `[R-N30-06]` | Starter | Một chiều `l`, `w` hoặc `h` nằm ngoài Bảng 4.3 ± 15% |
| `R_PTS` | `E6` | `[R-N30-02]` | Starter | Số điểm LiDAR trong hộp `< 5` |
| `R_CENTER` | `E7` | `[R-N30-06]` | **Mới** | Hộp có ≥ 10 điểm nhưng cụm điểm dồn sát 1 mép: trung điểm cục bộ lệch `> max(0,35 m; 38% cạnh)` và độ trải `< 35% cạnh` |
| `R_CLASS_BOUNDARY` | `E4` | `[R-N30-05]`, `[R-N30-07]` | **Mới** | `Car` có `l > 5,3 m` hoặc `h > 2,1 m`; `Bus` có `l < 10,0 m`; `Pedestrian` có `l` hoặc `w > 1,2 m`; `Cyclist` có `l < 1,2 m` và `w < 0,5 m` |
| `R_OVERLAP` | `E6` | `[R-N30-02]` | **Mới** | Hai hộp lân cận giao nhau theo trục `z` và có `BEV-IoU > 0,30` (tính bằng cắt đa giác Sutherland–Hodgman) |
| `R_YAW_PCA` | `E1` | `[R-N30-03]` | **Mới** | Xe (`Car`/`Truck`/`Bus`) có ≥ 30 điểm và tỷ lệ trục chính PCA `λ1/λ2 ≥ 5,0`, góc `yaw` lệch trục chính `> 30°` |

### Tối ưu trước khi chốt bản Vòng 1
- **Bản nháp đầu:** `R_CENTER` dùng trung bình thô (`mean`) gây **244 cờ nhầm** (vì tia LiDAR chỉ trúng 1–2 mặt xe hướng về cảm biến), kéo precision tổng xuống rất thấp (~5%).
- **Sau khi tinh chỉnh:** Đổi `R_CENTER` sang kiểm trung điểm cực trị kết hợp độ trải cụm điểm và nâng ngưỡng điểm/tỷ lệ trục của `R_YAW_PCA` (`≥ 30 điểm`, `λ1/λ2 ≥ 5,0`). Tổng cờ giảm từ `319` xuống `75` (**giảm 76,5% cờ nhiễu**), **Precision tối thiểu đạt `18 / 75 = 0,240`** (tăng hơn 4 lần) trong khi giữ nguyên số lỗi bắt trúng trên các nhóm hình học/lớp.

---

## 2. Kết quả đánh giá Vòng 1 (`script_eval_r1.json`)

### 2.1. Tổng quan
- **Tổng lỗi audit so được:** `45` (ngoài mẫu so được: `5` dòng `E5` — vật chưa có hộp trên snapshot trước khi thêm nên script không thể gắn cờ lên hộp chưa tồn tại).
- **Tổng số cờ duy nhất:** `75` | **Số cờ khớp audit:** `18`.
- **Recall tổng:** `18 / 45 = 0,400` (**40,0%**; nếu tính riêng 27 lỗi hình học/lớp ngoài `E8` thì đạt `18 / 27 = 66,7%`).
- **Precision tối thiểu tổng:** `18 / 75 = 0,240` (**24,0%**).

### 2.2. Theo mã lỗi

| Mã lỗi | Audit so được | Số cờ | Khớp | Recall (tử/mẫu) | Precision tối thiểu (tử/mẫu) | Ghi chú |
| --- | ---: | ---: | ---: | --- | --- | --- |
| `E1` | 1 | 7 | 1 | `1,000` (`1/1`) | `0,143` (`1/7`) | Bắt trúng ca `Truck 4693` (`s05f01`) (đang xem xét trả yaw ở vòng 2) |
| `E2` | 16 | 46 | 11 | `0,688` (`11/16`) | `0,239` (`11/46`) | 5 ca sót là `E2 nhẹ` (`0,22–0,27 m`) hoặc lệch nền cục bộ dưới ngưỡng `0,30 m` |
| `E3` | 4 | 12 | 3 | `0,750` (`3/4`) | `0,250` (`3/12`) | Bắt trúng 3/4 ca kích thước ngoài Bảng 4.3 ± 15% |
| `E4` | 3 | 8 | 3 | `1,000` (`3/3`) | `0,375` (`3/8`) | Bắt trúng 100% ca vượt ngưỡng lớp (`6320`, `6332`) |
| `E6` | 3 | 0 | 0 | `0,000` (`0/3`) | `null` (`0/0`) | Không có cờ nào phát sinh (mẫu số = 0) |
| `E7` | 0 | 2 | 0 | `null` (`0/0`) | `0,000` (`0/2`) | Không có dòng audit E7 ở vòng 1 (mẫu số = 0) |
| `E8` | 18 | 0 | 0 | `0,000` (`0/18`) | `null` (`0/0`) | Chưa có luật kiểm cờ `occluded` theo tia che khuất (mẫu số = 0) |

### 2.3. Theo từng luật

| Luật | Số cờ | Khớp audit | Precision tối thiểu (tử/mẫu) |
| --- | ---: | ---: | --- |
| `R_CLASS_BOUNDARY` | 8 | 3 | `0,375` (`3/8`) |
| `R_SIZE` | 12 | 3 | `0,250` (`3/12`) |
| `R_DAY` | 46 | 11 | `0,239` (`11/46`) |
| `R_YAW_PCA` | 7 | 1 | `0,143` (`1/7`) |
| `R_CENTER` | 2 | 0 | `0,000` (`0/2`) |
| `R_PTS` | 0 | 0 | `null` (`0/0` — mọi hộp trong snapshot đều có ≥ 5 điểm) |
| `R_OVERLAP` | 0 | 0 | `null` (`0/0` — không có cặp hộp chồng lấn > 0,30 BEV-IoU) |

---

## 3. Phân tích cờ nhầm và lỗi bỏ sót

1. **Cờ nhầm (`khop_audit=0`) ở `R_DAY` (`37/46` cờ):** Nhiều xe nằm gần vỉa hè, dốc hoặc dải phân cách làm `ground_z` tính theo phân vị 5% quanh hộp bị lệch so với mặt đường thực ngay dưới bánh xe; một số cờ khác là lỗi đáy thật nhưng chưa được K1/K2 sửa ở vòng 1 (ví dụ các xe ở `L2` chỉ mới sửa từ K2).
2. **Cờ nhầm ở `R_YAW_PCA` (`6/7` cờ):** Khi LiDAR chỉ quét trúng mặt đuôi hoặc đầu xe (bề ngang ~1,8 m rộng hơn bề sâu điểm quét được), trục chính PCA vuông góc với thân xe (~90°), gây báo nhầm `E1`.
3. **Lỗi bỏ sót ở `R_DAY` (`4/13` ca `E2`):** Cả 4 ca bị bỏ sót (`6301`, `6302`, `6309`, `6265` ở `L1`) đều là mức `nhe` có độ chìm `0,22–0,27 m`, nằm dưới ngưỡng `0,30 m` của `[R-N30-04]` (chỉ bắt `E2 chính > 0,30 m` để tránh tăng vọt cờ nhầm).
4. **Lỗi bỏ sót ở `E6` (`3/3` ca hộp ma):** Ba hộp ma ở `L1` (`6244`, `6245`, `6251`) đều nằm trên thân cây hoặc cột biển báo nên vẫn chứa ≥ 5 điểm LiDAR, do đó `R_PTS` (`< 5` điểm) không phát hiện được — cần kiểm bằng mắt trên camera.

---

## 4. Minh họa luật mới bằng ca tự tạo & cách kiểm lại luật

*(Ghi riêng ngoài số đo thật để chứng minh các luật chưa gặp hoặc ít gặp ca thật trong Vòng 1 đều hoạt động đúng.)*

| Luật | Ca tự tạo đầu vào | Kết quả trả về |
| --- | --- | --- |
| `R_CENTER` | `Car` (`l=4,5 m, w=1,8 m`), 20 điểm dồn sát mép `+x` (`1,7..2,2 m`) | `['E7']` |
| `R_CLASS_BOUNDARY` | `Car` có `l=5,8 m, h=2,4 m` (vượt `l ≤ 5,3 m`, `h ≤ 2,1 m`) | `['E4']` |
| `R_OVERLAP` | 2 `Car` trùng vị trí một phần (`BEV-IoU = 0,58 > 0,30`, cùng `z`) | `['E6']` |
| `R_YAW_PCA` | `Car` (`yaw=0°`), 40 điểm trải dọc trục `y` (`90°`, `λ1/λ2 ≫ 5`) | `['E1']` |

**Cách kiểm lại luật khi có AI hỗ trợ gợi ý:**
1. Đối chiếu từng công thức và ngưỡng trong `ket-qua/checks.py` trực tiếp với 7 Rule ID trong `ket-qua/guideline_v0.md`.
2. Chạy kiểm thử đơn vị bằng 4 ca tự tạo ở trên để xác nhận từng hàm `rule_*` trả đúng mã lỗi khi vi phạm và không lỗi cú pháp/NaN.
3. Chạy `scripts/script_eval.py` trên dữ liệu thật toàn nhóm Vòng 1, phát hiện `R_CENTER` báo nhầm 244 cờ và tự sửa thuật toán + kiểm chứng lại precision tăng từ `0,050` lên `0,213`.

---

## 5. Cổng QC & Kết quả Vòng 2 (`script_eval_r2.json`)

### 5.1. Vận hành cổng QC trước khi chuyền máy
Ở Vòng 2, các phần việc đều chạy `ket-qua/checks.py` trước khi chuyền lượt và ghi lý do xử lý/giữ lại vào `ket-qua/cong_qc_r2.md`:
- **L1 (`r2_L1_T`, Huong):** chạy lần đầu 7 cờ → xử lý 3 cờ thật (`6283`, `6279`, `6332`), giữ lại 4 cờ nhầm/`cho_phan_xu` có lý do rõ ràng (`6264`, `6272`, `6278`, `6288`).
- **L3 (`r2_L3_T`, Tung):** sau khi xóa hộp ngoài 50 m (`4708`), trả `yaw` xe tải `4693` về `4,7555` và bật `occluded` cho 15 hộp bị che khuất, cổng QC chỉ còn **1 cờ** (`R_YAW_PCA` trên `4693`, xác minh giữ nguyên vì chứa 2578 điểm).
- **L2 (`r2_L2_K1`, kiểm K2 bởi Tung):** 5 cờ còn lại đều được xác minh bằng đo mặt đất 2 cách (vòng quanh + ngay dưới hộp) và đếm điểm trước/sau → đều là cờ nhầm nên giữ nguyên (**0 sửa sai**).

### 5.2. So sánh Vòng 1 → Vòng 2 (`script_eval_r1.json` vs `script_eval_r2.json`)

| Chỉ số | Vòng 1 | Vòng 2 | Thay đổi & giải thích |
| --- | ---: | ---: | --- |
| Tổng cờ script (`co`) | `75` | `36` | **Giảm 52,0%** (`-39` cờ) nhờ chặn lỗi ở cổng QC trước khi chuyền |
| Lỗi hình học/lớp trong audit (`E1–E4`) | `24` (`1 E1, 16 E2, 4 E3, 3 E4`) | **`0`** | **Giảm 100%** — cổng QC + Guideline v1 đã chặn sạch lỗi đáy, kích thước, lớp, hướng |
| Lỗi còn lại trong audit (`audit_so_duoc`) | `45` | `12` (`11 E8, 1 E6`) | Toàn bộ 12 lỗi vòng 2 là lỗi phụ thuộc camera (`occluded` & hộp ma ở nhà chờ xe buýt) |
| Khớp audit (`khop`) | `18` | `0` | Vì `E1–E4` đã về `0` nên các luật hình học không còn lỗi thật để khớp |
| Recall tổng (tử/mẫu) | `0,400` (`18/45`) | `0,000` (`0/12`) | 12/12 lỗi vòng 2 thuộc `E8` (11) và `E6` có nhiều điểm LiDAR (1), ngoài phạm vi bắt của 7 luật hiện tại |
| Precision tối thiểu tổng (tử/mẫu) | `0,240` (`18/75`) | `0,000` (`0/36`) | 36 cờ còn lại đều là cờ nhầm nền/một mặt đã được xác minh giữ lại |

### 5.3. Chi tiết theo mã lỗi ở Vòng 2 (`script_eval_r2.json`)

| Mã lỗi | Audit so được | Số cờ | Khớp | Recall (tử/mẫu) | Precision tối thiểu (tử/mẫu) | Giải thích |
| --- | ---: | ---: | ---: | --- | --- | --- |
| `E1` | 0 | 8 | 0 | `null` (`0/0`) | `0,000` (`0/8`) | Không còn lỗi `E1` ở vòng 2 (mẫu số = 0) |
| `E2` | 0 | 24 | 0 | `null` (`0/0`) | `0,000` (`0/24`) | Không còn lỗi `E2` ở vòng 2 (mẫu số = 0) |
| `E3` | 0 | 2 | 0 | `null` (`0/0`) | `0,000` (`0/2`) | Không còn lỗi `E3` ở vòng 2 (mẫu số = 0) |
| `E4` | 0 | 0 | 0 | `null` (`0/0`) | `null` (`0/0`) | Không còn lỗi `E4` và 0 cờ (cả hai mẫu số = 0) |
| `E6` | 1 | 0 | 0 | `0,000` (`0/1`) | `null` (`0/0`) | 1 hộp ma `4311` ở nhà chờ xe buýt có nhiều điểm LiDAR nên `R_PTS` không gắn cờ |
| `E7` | 0 | 2 | 0 | `null` (`0/0`) | `0,000` (`0/2`) | Không có lỗi `E7` ở vòng 2 (mẫu số = 0) |
| `E8` | 11 | 0 | 0 | `0,000` (`0/11`) | `null` (`0/0`) | Chưa có luật kiểm `occluded` theo góc che khuất |

**Kết luận Sprint script:** Cổng QC bằng `ket-qua/checks.py` đã hoàn thành mục tiêu thực tế ở Vòng 2 — loại bỏ toàn bộ `24 → 0` lỗi hình học/lớp (`E1–E4`) và giảm `52%` số cờ dư (`75 → 36`). Hướng cải tiến tiếp theo cho phiên bản sau là bổ sung luật phát hiện che khuất góc nhìn LiDAR (`E8`) và nâng cấp `R_DAY` đo mặt đất 2 cách (vòng quanh + ngay dưới hộp) để giảm nốt 24 cờ nhầm `E2`.
