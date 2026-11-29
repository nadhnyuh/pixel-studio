# Pixel Studio — cách làm việc

Engine Python vẽ pixel art bằng code → content TikTok (khán giả quốc tế) + bán asset pack.
Thiết kế: `docs/superpowers/specs/2026-11-29-pixel-studio-design.md`. API: `README.md`.
Trả lời người dùng bằng tiếng Việt, ngắn gọn. Chữ trên hình, caption, hashtag, mô tả sản phẩm: **tiếng Anh** mặc định (tiếng Việt khi người dùng yêu cầu).

## Ở đâu
- `studio/` thư viện: palette, canvas, font (có tiếng Việt), animate, export, ipguard; `parts/` chi tiết dùng lại; convert (ảnh → pixel), review (ảnh soát).
- `brand/` linh vật, bảng màu nhà, mẫu khung chữ · `works/YYYY-MM-DD-<slug>/` mỗi tác phẩm (`brief.md`, `scene.py`, `out/` bị ignore, `final/`).
- `ideas/YYYY-Www.md` ý tưởng tuần · `shop/<pack>/` gói bán · `docs/research/` nghiên cứu (đọc mục cần, đừng đọc hết).
- Skill: `pixel-draw` (vẽ), `trend-scout` (ý tưởng tuần), `make-post` (gói bài đăng), `pack-assets` (gói shop).

## Đội
Trưởng nhóm (Claude chính) chia việc cho subagent theo vai (kỹ sư lõi, chuyển ảnh, hoạ sĩ, trinh sát + đóng gói), duyệt từng phần. Mỗi người chỉ sửa file của mình; cần đổi API của người khác thì báo trưởng nhóm.

## Luật
1. **IP gốc cho mọi thứ đăng hoặc bán.** Không tên/nhân vật/logo của người khác (Goku, Ghibli, Pokémon…). `make-post` và `pack-assets` phải qua `python3 -m studio.ipguard <files>`. Fan art chỉ để cá nhân, ghi `fan_art: personal` trong brief. Không chỉ né tên: không vẽ nhân vật nhìn giống.
2. **Không dùng AI tạo ảnh** cho art đăng/bán (lợi thế "No AI", quyền tác giả). Không xoá metadata C2PA để né nhãn.
3. **Tự soát trước khi giao**: render → `studio.review` + tự mở ảnh soát → sửa tối đa 3 vòng → giao kèm 1 dòng điểm yếu còn lại.
4. Dùng thư viện, không viết lại engine. Cái gì dùng lại được thì đưa vào `parts/` (qua người phụ trách).
5. **Commit sớm, thường xuyên** (container bị xoá sau phiên). Chỉ commit file của mình; gặp `index.lock` thì chờ rồi thử lại. **Chỉ trưởng nhóm push.**
6. `python3 -m pytest -q` phải xanh trước khi commit code. Kết quả tất định (seed cố định).
