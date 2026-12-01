# HANDOFF — Pixel Studio (cập nhật 2026-11-30)

Người dùng: tiếng Việt, thẳng, **tiết kiệm token**. Đọc file này + `CLAUDE.md` là đủ để bắt đầu — KHÔNG đọc lại docs/research toàn văn.

## Đang ở đâu
- **Giai đoạn: HOÀN THIỆN HỆ THỐNG** (người dùng chốt: dừng làm sản phẩm cho tới khi hệ thống đạt 10/10 theo `docs/system-rubric.md`).
- Đội mới đã duyệt (`.claude/agents/`): art-director **opus**, artist **sonnet**, toolsmith **sonnet**, editor **haiku**, trend-scout **haiku**. Tối đa 2 subagent song song.
- Quyết định: **không dùng AI tạo ảnh ở bất kỳ khâu nào**. Kênh nhắm quốc tế → chữ trên hình tiếng Anh. Master vuông 320×320 → cắt 16:9 (chính) + 9:16. Phong cách đích: pixel điện ảnh (1 tông chủ đạo + 1 nguồn sáng nhấn), format lyric-edit. Không cần app/dashboard; có thể làm trang gallery duyệt sau.

## Việc tiếp theo (phiên mới)
1. Đọc chấm hệ thống mới nhất `docs/system-eval/` (số lớn nhất); mục CHƯA chờ người dùng quyết, không tự thêm vòng.
2. Lead điều phối toolsmith/artist/editor xử lý gap (≤2 song song), push sau mỗi mục.
3. Lặp: art-director chấm lại → đến khi 8/8 mục ĐẠT. Mục 1 & 7 dùng **cảnh THỬ nhỏ**, không phải sản phẩm.
4. Đóng gói: cập nhật skills/README/CLAUDE.md theo thực tế; báo người dùng; phiên sau bắt đầu **dự án đầu tiên** (≥1 sản phẩm/ngày, art-director ≥9/10 rồi người dùng duyệt mắt).

## Tài sản hiện có
- Engine `studio/` (palette, canvas, font, animate, export + crop_master/derive_vertical, convert, review kind='cinematic', fx ánh sáng + colour cycling, 10 bảng màu mood, sequence lyric-edit, ipguard). pytest xanh (chạy `python3 -m pytest -q` để biết số test).
- Skills: pixel-draw (lean mode), make-post, pack-assets, trend-scout. Lean docs: `.claude/skills/pixel-draw/references/{cinematic-cheatsheet,lessons,api-cheatsheet}.md`.
- Cảnh mẫu (dùng làm template, chưa phải sản phẩm đăng):
  - `works/2026-11-30-cloud-sea` — v2 (AD v3: 6/10).
  - `works/2026-11-30-snow-lamp` — v1 (AD v3: 5/10); bản sửa dở lưu ở `v2-partial.patch`.
  - `works/2026-11-30-neon-alley` — v1 (AD v3: 5/10). Người dùng bắt lỗi **xe máy nghiêng/không chạm đất** (đã vào lessons.md).
- Phê bình v1: `works/*/critique/`. Nghiên cứu: `docs/research/` (chỉ tra cứu khi cần).
- Nhánh `wip-snapshot` trên GitHub = bản chụp việc dở (có thể bỏ qua).

## Trạng thái từng tác phẩm (đồng bộ với dòng `status:` trong brief.md)
| Tác phẩm | Trạng thái | Điểm AD | Việc tiếp theo |
|---|---|---|---|
| `2026-11-29-rainy-desk` | v1 xong | chưa chấm | AD chấm v1 |
| `2026-11-29-summer-field` | v1 xong | chưa chấm | AD chấm v1 |
| `2026-11-30-cloud-sea` | v2 | AD v3 6/10 | sửa mặt trời + chiều sâu |
| `2026-11-30-neon-alley` | v1 xong | AD v3 5/10 | sáng/quầng/người-ánh sáng |
| `2026-11-30-payday-meme` | v1 still | chưa chấm | chốt mascot, thử loop 6 s |
| `2026-11-30-snow-lamp` | v1 (v2 dở: `v2-partial.patch`) | AD v3 5/10 | người, cành, chiều sâu (`critique/v3.md`) |
| `2026-12-01-test-pier-lantern` | cảnh THỬ; bản mới nhất = scene_vN.py cao nhất, `final/` = bản đó, bản cũ ở `final/v1..` | AD: 6.5 qua v1–v5; v6 7/10 (`critique/v8.md`, lượt cuối) | dừng vòng tự động; người dùng quyết (`docs/system-eval/v7.md`) |

## Quy tắc vận hành
- **Cập nhật trạng thái**: mỗi commit đổi bản/điểm của một tác phẩm phải sửa luôn dòng 1 `status:` của `brief.md` + dòng trong bảng ở HANDOFF.md (không ghi số test cụ thể).
- Commit sớm; chỉ lead push (`git push origin main`). Hook nhắc commit → việc dở của người khác thì chụp lên `wip-snapshot`, không commit vào main.
- Gặp giới hạn 5 giờ: subagent dừng giữa chừng → khi reset, SendMessage để nó làm tiếp (không tạo mới).
- Mỗi lỗi người dùng chỉ ra → 1 dòng vào `lessons.md`.

## Hệ thống (AD v4, 2026-11-30): 4/8 — đạt 2,3,4,8; CHƯA 1,5,6,7. Thang chấm đã hiệu chỉnh bằng 8 cặp so sánh của người dùng (`docs/briefs/calibration.md`). AD v5: 5/8; v6: 6/8; **v7 (lượt cuối): 7/8, CHƯA mục 7** (cảnh thử 7/10 < 8). Token đo thật ở `docs/token-budget.md`.

## Chờ người dùng (ghi tự động 2026-11-30 đêm)
- Sửa `.claude/skills/make-post/SKILL.md` bị hệ thống chặn: dòng `save_mp4(tall, ..., scale=6)` phải là `scale=1` (compose_vertical đã ra 1080×1920) và nói rõ import đúng file cảnh cuối (scene.py hay scene_vN.py). Bản vá: `docs/skill-staging/2026-12-01-make-post-fixes.patch` (mô tả, chưa dạng diff chuẩn). Cũng chưa áp: 1 dòng lessons về 'một tông màu' (bài học dựa trên so cặp của người dùng).
- Mục 1 đã chạy đầu-cuối: make-post render 17.7 s cho 8 s clip; 2 lỗi skill nói trên.
- **Mục 7 (AD v7: hệ thống 7/8)**: cảnh thử v6 đạt 7/10, cần ≥8. Đã hết lượt tự quyết. Nguyên nhân gốc theo AD: bố cục trong brief khoá trần điểm (tâm điểm nhỏ ~24px, dải giá trị hẹp) và chưa có thước định nghĩa mức 8. Chọn: (A) chấp nhận 7/8, sang dự án thật, đặt cỡ tâm điểm + dải giá trị ngay trong brief; (B) người dùng so thêm vài cặp để định nghĩa mức 8 rồi chạy 1 lượt nữa.
- ĐÃ DUYỆT & ÁP (người dùng duyệt): sửa make-post (scale=1, import scene mới nhất) + dòng lessons 'một tông màu'. Còn chờ: chọn A/B cho mục 7.
