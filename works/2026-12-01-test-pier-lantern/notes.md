# test-pier-lantern — cảnh THỬ (không phải sản phẩm) — artist/sonnet, 2026-11-30

Trạng thái: v1 xong sau 3 vòng sửa, chờ art-director chấm (mục 1 & 7 system-eval).

## Lệnh
- Đọc: HANDOFF, system-eval/v1.md mục 1/7, 3 cheatsheet (13 KB), neon/snow-lamp notes. Không copy được nguyên template (744 dòng) nên viết scene.py ~120 dòng mới theo skeleton + fx (không chép phần tự viết).
- `python3 works/2026-12-01-test-pier-lantern/scene.py` (wip + review, ~5 s)
- `python3 works/2026-12-01-test-pier-lantern/scene.py --final` (xuất final/, ~10 s)
- `python3 -m studio.ipguard works/2026-12-01-test-pier-lantern/brief.md`

## Thời gian / token
- Tổng ~10 phút tường, 1 lần viết + 3 vòng sửa, 2 lần mở ảnh (vòng 1 x3 960px, cuối 640x360) + 1 ảnh đầu = 3 ảnh (vượt 2 một lần: ảnh vòng-1 sau khi sửa ramp).
- Ước lượng token: ~55k vào (đọc docs ~10k, đọc API, bash output review ~12k, 3 ảnh ~4k), ~12k ra.

## Vòng sửa (theo số review)
1. Seam 0.61: fog_layer `offset` phải là bội của W (không phải 60/120) -> seam 0. Sao nhấp nháy dùng int(t*1.5) cho tuần hoàn.
2. Vũng sáng xám-tím như bia bắn (key ramp trung tính): đổi `light_ramp(key='acc_1', amount=1, lift=.14)`, falloff quad, bỏ vũng ellipse thứ 2 trên sàn.
3. Phản chiếu cách xa nguồn 125px (stretch 2.5) -> stretch 1.25 + source chỉ phần sáng; vignette 0.9 -> 0.5 (quầng đen to).
Chuyển động 0.5% -> thêm 9 con ngài quanh đèn + mây trôi + sương cuộn: 0.6% (vẫn <2%).

## Kết quả cuối (final/review.txt)
seam 0; dark 86%; accent 1 nguồn, 0.36% diện tích, L .73; floor .118; hue 0.99. Cảnh báo còn: orphans 1.7% (sao/ngài/mây 1px — nên cho `mask=`), values .18 (2/5), thumbnail .077, mood_colors 13 (<20), key_value p99 .62 (<.65), motion ~0.6% (<2%).

## Điểm yếu thật
- Quầng đèn là đĩa dither tròn đều (đúng lỗi "bia bắn" trong lessons), phản chiếu hơi oval.
- Cảnh phẳng/ít màu (13), chuyển động thấp, boat/pier đen đặc ít chất liệu; foreground chỉ lọt 16:9 một phần.

## Thiếu trong parts/fx (đề xuất cho toolsmith)
- `parts.pier/dock(c, x0, x1, y, post_gap)` + `parts.lamp_post(c, x, y, h)` upright có bóng (tự viết trong scene.py).
- `parts.boat.rowboat/sailboat`; `parts.reeds` (cụm lau gió).
- `parts.sky.stars(c, n, seed, t, twinkle)` tuần hoàn + `parts.weather.moths/fireflies(c, center, light_ramp)`.
- `fx.light_pool(..., shape='irregular')`/halo vỡ nhiễu để tránh đĩa tròn; `fx.reflection(source='lights')` giúp tạo vệt dọc đứt quãng sát nguồn mà không cần tự lọc `lamp_only`.
- `light_ramp(key=...)` phải là tên cột đầy đủ (`acc_1`), thông báo lỗi `KeyError 'acc'` không gợi ý; nên nhận tiền tố. `fog_layer.offset` cần ghi rõ "bội của canvas.w".
- review: orphans nên tự loại sao/hạt sáng (FX) không cần mask thủ công.
