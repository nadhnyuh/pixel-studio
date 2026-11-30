# Ngân sách token — Pixel Studio (2026-12-01)

Mục đích: biết một sản phẩm ≥9/10 tốn bao nhiêu token và có vừa một phiên ~5 giờ không. Phân biệt rõ **đã đo** và **ước lượng**.

## 1. Số liệu đã có

| Nguồn | Việc | Token | Thời gian | Ghi chú |
|---|---|---|---|---|
| `works/2026-12-01-test-pier-lantern/notes.md` | artist vẽ cảnh THỬ: 1 lần viết + 3 vòng sửa + xuất final | ~55k vào + ~12k ra ≈ **67k** | ~10 phút tường | Ước lượng của artist, không phải bộ đếm của công cụ. 3 ảnh xem ≈ 4k. |
| `works/2026-11-30-cloud-sea/critique/v1-AD.md`, `works/2026-11-30-snow-lamp/critique/v1-AD.md` | art-director chấm 1 bản | **không ghi** | không ghi | Chỉ có 2 bản chấm AD trong repo, không có số token. |
| Ghi chú nhiệm vụ: "3 bản chấm art-director ~90k" | 3 lần chấm | ~90k (≈30k/lần) | — | **Chưa xác minh**: không tìm thấy trong file nào. Dùng như giả định, không phải số đo. |

Kết luận từ số đo: chỉ có **một** vòng artist được ghi lại. Chưa có số đo cho toolsmith, editor, trend-scout, và chưa có vòng AD nào ghi token.

## 2. Ngân sách theo vai (mục tiêu, không phải quota)

| Vai | Model | Mỗi lượt | Căn cứ |
|---|---|---|---|
| art-director | opus | ≤35k / lần chấm | giả định 30k (chưa đo) |
| artist | sonnet | ≤70k / chu kỳ (viết + ≤3 vòng sửa) | **đo**: 67k |
| toolsmith | sonnet | ≤40k / part kèm test | chưa đo, mục tiêu |
| editor | haiku | ≤15k / lần xuất (16:9 + 9:16 + gói) | chưa đo, mục tiêu |
| trend-scout | haiku | ≤20k / tuần | chưa đo; đọc theo mục § (xem skill) |

Quy tắc giữ ngân sách: đọc docs theo mục `grep -n "^## "` rồi đọc đúng khoảng; không đọc `docs/research` toàn văn; mỗi vòng sửa phải có lý do từ phê bình có số.

## 3. Ước tính: 1 sản phẩm đạt ≥9/10

Giả định một chu kỳ: artist (1 chu kỳ đo được) + AD chấm + editor xuất.

| Bước | Token ước lượng |
|---|---|
| artist, 1 chu kỳ (đo) | ~67k |
| AD chấm ×3 (giả định 30k/lần) | ~90k |
| editor xuất 16:9 + 9:16 + gói | ~15k (mục tiêu) |
| **Tổng, nếu đạt sau 3 lần chấm** | **~170k** |
| Dự phòng 1 chu kỳ sửa thêm (artist + AD) | +~100k |
| **Khoảng dự kiến** | **~170k–270k** |

Thời gian tường: một chu kỳ artist ~10 phút. 5 giờ ≈ 300 phút, nên **giới hạn thời gian không phải điểm nghẽn**; nếu có giới hạn thì là quota token của phiên.

## 4. Trả lời câu hỏi: 1 sản phẩm ≥9/10 có vừa một phiên ~5 giờ không?

**Chưa kết luận được.** Lý do:
- Quota token của phiên không có số trong repo, nên không so được với ~170k–270k.
- Chỉ có một chu kỳ artist được đo. Chưa có số AD, toolsmith, editor thật.
- Chưa có sản phẩm nào đạt ≥9/10 để đo tổng.

Với giả định hiện tại (~170k khi đạt sau 3 lần chấm), một phiên có thể đủ nếu quota phiên ≥ ~300k token. Đây là giả định về quota, cần người dùng xác nhận.

## 5. Việc cần làm để có số thật

1. Ghi số token thật cho mỗi lượt AD và editor vào `works/<tác phẩm>/notes.md` (dùng `claude-mem:agent-cost-report` nếu có, hoặc ghi ước lượng kèm nhãn "ước lượng").
2. Chạy cảnh THỬ đến khi AD chấm; cập nhật bảng mục 1 bằng số đo.
3. Sau một sản phẩm thật đạt ≥9/10, so tổng với mục 3 và sửa ngân sách mục 2.
