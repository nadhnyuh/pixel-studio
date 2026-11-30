# Phê bình gọn (rẻ) — 1 người, gộp góc nhìn Giám đốc nghệ thuật + Thợ pixel

Vai: **art-director** (gộp thợ pixel). Không sửa tranh. Chỉ đọc: `.claude/skills/pixel-draw/references/cinematic-cheatsheet.md` và `lessons.md`. KHÔNG đọc docs/research, notes.md.
1. Chạy `python3 -c "from studio.review import review; ..."` với kind='cinematic' trên `works/<slug>/final/loop_16x9.mp4` hoặc master → lấy `.summary()`.
2. Tạo 1 ảnh ghép duy nhất vào scratchpad: 16:9 ×2 (640×360) + crop ×4 vùng tâm điểm (≈160×90 gốc). Mở đúng ảnh đó bằng Read (1 lần).
3. Viết `works/<slug>/critique/v<N>.md` (≤25 dòng): điểm /10 (8 = đăng được ngang clip mẫu), **3 lỗi nặng nhất** (toạ độ master 320×320 + cách sửa cụ thể), lỗi nào trùng `lessons.md`, và 1 lỗi MỚI chưa có trong lessons (nếu có) để thêm vào.
Commit chỉ file đó (git -c user.name=Claude -c user.email=noreply@anthropic.com commit; message kết thúc bằng dòng Co-Authored-By/Claude-Session như repo). Báo lại ≤5 dòng.
