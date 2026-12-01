# Phê bình gọn (rẻ) — 1 người, gộp góc nhìn Giám đốc nghệ thuật + Thợ pixel

Vai: **art-director** (gộp thợ pixel). Không sửa tranh. Chỉ đọc: `.claude/skills/pixel-draw/references/cinematic-cheatsheet.md` và `lessons.md`. KHÔNG đọc docs/research, notes.md.
0. Đọc `docs/briefs/calibration.md` (thang chấm hiệu chỉnh theo mắt người dùng: 9/10 và 5/10 trông thế nào) TRƯỚC khi chấm; nếu file chưa có thì bỏ qua và ghi chú.
1. Chạy `python3 -c "from studio.review import review; ..."` với kind='cinematic' trên `works/<slug>/final/loop_16x9.mp4` hoặc master → lấy `.summary()`.
2. Tạo 1 ảnh ghép duy nhất vào scratchpad: 16:9 ×2 (640×360) + crop ×4 vùng tâm điểm (≈160×90 gốc). Mở đúng ảnh đó bằng Read (1 lần).
3. Viết `works/<slug>/critique/v<N>.md` (≤25 dòng): điểm /10 (8 = đăng được ngang clip mẫu), **3 lỗi nặng nhất** (toạ độ master 320×320 + cách sửa cụ thể), lỗi nào trùng `lessons.md`, và 1 lỗi MỚI chưa có trong lessons (nếu có) để thêm vào.

**Checklist bắt buộc (người dùng bổ sung 2026-11-30)** — mỗi dòng đạt/không + 1 bằng chứng (toạ độ), mỗi mục "không" trừ điểm:
- [ ] Mặt trời/nguồn sáng lớn: ≥3 lớp màu (lõi / vành / quầng), quầng KHÔNG đồng tâm đều; có rim light ấm lên vật gần.
- [ ] Người/nhân vật: tỉ lệ đúng so với cột đèn, cây, ghế; cùng hướng sáng với nguồn; có bóng đổ đúng hướng; gắn với ánh sáng (không đứng trơ).
- [ ] Cây/cành: dày → mảnh dần, không song song, góc rẽ lệch; tuyết/lá đọng không đều.
- [ ] Chiều sâu: 3 lớp tiền/trung/hậu khác nhau rõ về độ sáng VÀ bão hòa; hậu cảnh nhạt-lạnh hơn trung cảnh; có vật khung tiền cảnh. Đối chiếu check độ sâu của studio.review.
Commit chỉ file đó (git -c user.name=Claude -c user.email=noreply@anthropic.com commit; message kết thúc bằng dòng Co-Authored-By/Claude-Session như repo). Báo lại ≤5 dòng.
