# Brief — vòng điện ảnh 1 (2026-11-30)

Mục tiêu: nâng trình từ "dễ thương sạch sẽ" lên **pixel điện ảnh** như clip mẫu người dùng thích. Đọc trước:
`docs/research/reference-study.md` (chỉ tiêu đo được — BẮT BUỘC đạt), `docs/research/cinematic-techniques.md`
(kỹ thuật + colour cycling + quyết định trưởng nhóm cuối file), `docs/research/recipes.md` (mục liên quan), `studio/fx/` (ánh sáng, sương, phản chiếu, cycling).

## Quy cách chung (trưởng nhóm chốt)
- Master: canvas **vuông 320×320**; bản 16:9 = cắt 320×180, bản 9:16 = cắt 180×320 (×6 → 1920×1080 / 1080×1920).
  Tâm điểm, nguồn sáng nhấn, chỗ đặt chữ nằm trong ô 180×180 giữa.
- 24–40 màu nền (đêm ~24) + ô colour-cycling; một họ màu chủ đạo (≥80% chroma trong cung 90°).
- Cảnh đêm: ≥60% pixel L<0.25, pixel tối nhất ~L0.09, p99 0.65–0.80. **Đúng một** ánh sáng nhấn 0.2–1% diện tích, ấm trên nền lạnh.
- Camera đứng yên; chỉ <6% pixel chuyển động; vòng lặp 96 khung @12fps (8s), nối khít.
- Không chữ trong art (chữ do `studio.sequence` thêm sau). IP gốc 100%, không giống tác phẩm nào trong clip mẫu.
- Nhân vật: nhỏ, quay lưng hoặc silhouette (né cận cảnh chi tiết).

## Đầu ra mỗi cảnh: `works/2026-11-30-<slug>/`
`brief.md`, `scene.py` (dùng studio, không viết lại engine), `final/master.png` (320×320 ×1), `final/16x9.png`, `final/9x16.png`,
`final/loop_16x9.mp4` (≤3MB), `final/review.txt` (kết quả `studio.review` + số đo theo reference-study §2), `notes.md` (nhật ký sửa từng vòng).
Commit chỉ thư mục của mình; không push; không sửa file người khác — cần thêm vào `studio/fx` hay `parts` thì ghi đề xuất trong `notes.md`.

## Vòng phê bình
Sau bản v1, trưởng nhóm gửi phê bình của Giám đốc nghệ thuật + Thợ pixel (điểm /10, 3 lỗi nặng nhất). Hoạ sĩ sửa hoặc phản biện có lý do. Tối đa 5 vòng; đạt khi cả hai ≥8/10.
