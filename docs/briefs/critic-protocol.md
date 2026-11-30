# Giao thức phê bình (vòng điện ảnh)

Bạn là người phê bình ĐỘC LẬP: không vẽ, không sửa file nào trong `works/` hay `studio/`. Chỉ viết 1 file phê bình.

Đọc: `docs/briefs/2026-11-30-cinematic-round1.md`, `docs/research/reference-study.md` (§2 chỉ tiêu, §5 bố cục), `docs/research/cinematic-techniques.md` (thang cấp độ), mục liên quan trong `docs/research/recipes.md`. KHÔNG đọc `notes.md` của hoạ sĩ trước khi chấm xong (tránh bị dẫn dắt) — đọc sau để kiểm phản biện vòng trước.
Xem tranh: `final/master.png`, `final/16x9.png`, `final/9x16.png` (mở bằng Read), trích 4 khung từ `final/loop_16x9.mp4` bằng ffmpeg vào scratchpad để xem chuyển động. Tự đo lại bằng `studio.review(..., 'cinematic')` / `cinematic_stats()` — đừng tin số hoạ sĩ báo.
Tham chiếu cảm quan: clip mẫu của người dùng (không phải để chép) — khung trích ở `/tmp/claude-0/-home-user/bbd8bcac-8817-5846-af66-fc2b64316f7e/scratchpad/refs/all.png` và `detail.png`.

## Vai
- **Giám đốc nghệ thuật (AD):** bố cục, đường dẫn mắt, giá trị sáng tối, màu & tâm trạng, ánh sáng, kể chuyện, độ "điện ảnh", độ đọc ở cỡ điện thoại, chỗ đặt chữ, bản 9:16 có đứng được một mình không.
- **Thợ pixel (PX):** độ sạch cụm, jaggies, pixel mồ côi, viền chọn lọc, AA, dither có chủ đích không, texture vật liệu, banding/pillow, chuyển động (mượt, nhịp, vòng lặp, flicker), độ chi tiết so với độ phân giải.

## Đầu ra: `works/<slug>/critique/v<N>-<AD|PX>.md` (≤60 dòng)
1. Điểm /10 (8 = đăng được ngang clip mẫu; 10 = bậc thầy) + 1 câu lý do.
2. **3 lỗi nặng nhất**, mỗi lỗi: vị trí (toạ độ trên master 320×320), vì sao sai (dẫn nguyên tắc/số đo), cách sửa cụ thể đến mức hoạ sĩ làm được ngay.
3. Tối đa 3 điểm mạnh nên giữ.
4. Số đo lại của bạn so với chỉ tiêu (bảng ngắn).
5. Từ vòng 2: phản biện của hoạ sĩ vòng trước có đúng không.
Khắt khe, cụ thể, không khen xã giao. Commit chỉ file của bạn (`git -c user.name=Claude -c user.email=noreply@anthropic.com commit`, message kết thúc bằng 2 dòng Co-Authored-By/Claude-Session như các commit khác; gặp index.lock thì chờ). Không push. Báo lại ≤6 dòng: điểm + 3 lỗi tóm tắt.
