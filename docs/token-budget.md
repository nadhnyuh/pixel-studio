# Ngân sách token — Pixel Studio (đo thật 2026-11-30)

**Nguồn đo**: số `subagent_tokens` mà hệ thống ghi cho mỗi lượt chạy subagent trong phiên này (tổng token model xử lý của lượt đó, gồm đọc ngữ cảnh; không phải số tiền). Đã bỏ các ước lượng cũ (artist 67k, AD 30k) — thực tế cao hơn 3×. Đây là số đo thật, nhưng một lượt `SendMessage` làm tiếp có thể tính cộng dồn; coi là cận trên.

## 1. Đo được (mỗi lượt chạy)

| Vai | Model | Lượt ghi nhận | Token / lượt |
|---|---|---|---|
| art-director (chấm 1 cảnh hoặc hệ thống) | opus | 8 lượt | **86k–107k** (TB ~95k) |
| artist (1 bản + ≤3 vòng sửa) | sonnet | 8 lượt | **96k–158k** (TB ~130k) |
| toolsmith (1 gói parts/check có test) | sonnet | 8 lượt | **85k–158k** (TB ~110k) |
| editor (make-post / index / skill) | haiku | 4 lượt | **100k–122k** |
| subagent tìm ảnh (web) | opus | 1 lượt | 84k |

Thời gian tường: artist 1 bản ≈ 5–11 phút (v2 ~11 phút); make-post render 17.7 s cho clip 8 s; AD chấm 1–3 phút.

## 2. Một chu trình đầy đủ (artist → review → AD chấm → sửa → editor xuất)

| Bước | Token |
|---|---|
| artist vẽ bản đầu | ~130k |
| AD chấm | ~95k |
| artist sửa theo phê bình | ~130k |
| AD chấm lại | ~95k |
| editor xuất 16:9 + 9:16 + gói | ~115k |
| **Tổng, 1 chu trình có 1 vòng sửa** | **≈ 565k** |

## 3. Một sản phẩm ≥9/10 có vừa 1 phiên ~5 giờ không?

- Giả định 3 lần chấm AD + 3 lần artist + editor: 3×95 + 3×130 + 115 ≈ **0.8M token**.
- Phiên này chạm giới hạn 5 giờ sau ~25 lượt subagent (≈ **2.5M token** cộng dồn, ước lượng từ các số đo trên, nhiều lượt dùng opus). Vậy **1 sản phẩm tốn khoảng 1/3 hạn mức 5 giờ → vừa, làm được ≈ 2–3 sản phẩm/phiên nếu không phát sinh việc hệ thống.**
- Mục tiêu "≥1 sản phẩm/ngày" khả thi về token. Nút thắt hiện là **chất lượng** (cảnh thử kẹt 6–6.5/10 sau 4 bản), không phải token.

## 4. Cách giữ ngân sách

- Artist: đọc đúng chủ đề `docs/references/`, `works/INDEX.md`, 1 lần mở ảnh giữa + 1 lần cuối; vòng sửa không cải thiện → dừng.
- AD: 1 ảnh ghép/lần, không đọc `docs/research`, `notes.md`.
- Trưởng nhóm: không đọc hộ output subagent, chỉ nhận ≤50 từ.
- Đổi lượt artist sang tự làm lại từ đầu (v2/v3…) tốn ~130k/lần và không chắc tăng điểm; ưu tiên bổ sung `studio/parts` trước.
