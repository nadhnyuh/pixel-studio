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

## v2 — vẽ lại bằng parts mới (toolsmith 009d9ac), 3 vòng
1. Thay tự viết bằng `pier.pier/sailboat/rowboat` (màu truyền `colors=` mood: mặc định là tên house -> KeyError), `reeds.reeds`, `weather.moths/fireflies` (cũng phải truyền colors), `light_pool(shape='irregular')`, `reflection(lights=[LAMP])`. Vũng sáng không còn bia bắn (nhưng hơi méo hình tim, irregularity .35 hơi cao -> thử .2).
2. Motion 0.6% -> 2.0%: sheen phản chiếu phủ 80 hàng nước, ripple (2,6), + lớp sương mặt nước cuộn ngược (offset bội W).
3. Orphans (dither nước/sương, 2.7%): bỏ dither ở sheen, soft .3 ở sương -> 1.9%. Thử `mask=` thì orphan 0.3% nhưng `orphan_fx_mask` WARN (che 55% khung) -> bỏ, không gian lận.
Số cuối: seam 0; motion ~1.9-2.0% (sát ngưỡng); dark 77%; colors 15 (cần 20); orphans 1.9% WARN; values .24 WARN; thumbnail .083 WARN; p99 .74 PASS; accent 1 nguồn PASS.
Yếu: thuyền buồm nổi bật quá, thân thuyền/trụ cầu chìm vào tối, halo hơi hình tim, màu còn ít.
Thiếu: parts mặc định màu tên house -> nên auto-map theo palette (ramp mat_/acc_); review orphan chưa miễn dither của reflection/fog.

## v3 — sửa theo critique/v1.md (AD 6/10), 3 vòng
1. Phản chiếu: bỏ `reflection(lights=)` (đèn cao 50px -> phản chiếu rơi cách 110px). Tự vẽ `streak()` 1 vệt liền từ chân trụ (205,174) xuống 58px, rộng 9->1, sáng nhất sát nguồn, lệch ripple sin + khuyết ngẫu nhiên. Sheen nước phản chiếu TRƯỚC khi vẽ đèn (không lặp lại đèn). Quầng: irregularity .35 -> .07, soft .25, 5 bậc, r28 (hết hình tim). Buồm: amb_7/amb_5 + viền ấm 1px phía đèn (sail_rim).
2. Chiều sâu: đồi xa amb_3 (nhạt/lạnh hơn), đồi gần amb_2, sương dày .8 ở chân đồi, đá tiền cảnh lớn + cọc + lau trong khung 16:9. Nước giữa tối hơn (amb_1) để mid < back. Sky horizon lên amb_3 khiến dark 49% -> chỉnh lại 71%.
3. Motion 1.35% -> 2.5% (sheen ripple 5, sương nước x1.5 tốc độ, 22 đom đóm). review truyền `layers=` rect (hậu cảnh = dải đồi y110-160 master) -> depth PASS L .25/.23/.17.
Số cuối: seam 0, dark 71%, motion 2.5%, light_sources 1, depth PASS. Còn WARN: orphans 1.6%, values .18, thumbnail .086, colors 15.
Yếu: phản chiếu streak hơi cứng/ít màu, nước giữa vẫn phẳng, sheen có dải xám sáng ngang (band) ở y~230, lan can cọc phản chiếu như hàng rào, 15 màu.

## v4 (vòng cuối) — sửa theo critique/v2.md (AD 6.5/10)
1. Quầng: bỏ light_pool halo (irregular vẫn ra đĩa), tự vẽ `halo()` 5 bậc đặc (kem key_3 / key_2 / key_1 / lạnh amb_6 / amb_5), bán kính méo ±2px theo góc (sin 3/5/9), không dither, chỉ làm sáng không làm tối nền. target_rings 1 PASS.
2. Dải xám: sheen chỉ trong nón dưới đèn (mask, rộng dần, viền rung ±3px, khuyết lỗ), sương chân đồi .8 -> .55 (nguyên nhân dải ngang). Bóng cọc: giờ chỉ vài cọc trong nón và bị ripple 7px làm lệch/đứt; chưa vẽ lại pier với cọc dài ngắn khác nhau (vẫn đều ở thân cọc thật).
3. Rim ấm: `rims()` viền 1px mặt sàn x160-320 (acc_0 gần đèn -> key_1 xa), đỉnh thùng/lan can, cạnh thùng phía đèn.
Số cuối: seam 0, motion 2.4%, light_sources 1, target_rings 1, depth PASS (.084), colors 17 (từ 15), dark 77%. Còn WARN: values .24 (vẫn 2/5 theo check), thumbnail .074 (tụt từ .086), key_value p99 .62, orphans 1.7%, silhouette 2.1.
Yếu thật: values/thumbnail chưa đạt (không thêm được bậc giữa mà không gây dải ngang), halo hơi giống bản đồ đường đồng mức/có góc cạnh, cọc sàn vẫn đều, p99 giảm vì halo nhỏ.

## v2 — viết lại bằng parts (scene_v2.py), bắt đầu 14:29 UTC (date -u) 2026-11-30
round 1: before (v1 final: 9 warn/1 fail, motion 2.4%, depth L .25/.21/.16 PASS, values .238 2/5, 17 màu, p99 .62, thumb .075, flicker 552 FAIL, target_rings 11, band 4) → after (v2 lần dựng đầu, 9 warn/0 fail, motion 1.9%, values .18, 16 màu, p99 .51, thumb .065, flicker 5, rings 0 PASS) → sau chỉnh halo ấm/buồm sáng: 10 warn/0 fail, p99 .62, thumb .076 (tốt hơn), flicker 30 (xấu hơn), accent_share 1.1% WARN mới.
round 2: before 9 warn/0 fail (motion 1.9%, values .181, p99 .62, 15 col, thumb .073, flicker 30, band 4) → (xem dưới)
round 2: before 9 warn → after 8 warn (flicker 30→1: dither sương mặt nước nhảy trên vệt phản chiếu → mask=~cone; band 4→3 nhờ gradient+cụm cây trên đồi; motion 1.9→2.2% PASS; values .181 chưa đổi, p99 .62, 15 màu, thumb .070)
round 3: before 8 warn (values .181, p99 .62, 15 màu, thumb .070, band 3, orphans 1.8%) → (xem dưới)
round 3: before 8 warn → after 9-10 warn (nâng chân trời/đỉnh đồi/lõi đèn: values .181→.199 nhưng dark_share 58% WARN + light_sources 2 WARN mới) → KHÔNG cải thiện, DỪNG, hoàn nguyên về trạng thái vòng 2 (8 warn/0 fail).
Kết thúc 14:33 UTC. Số cuối v2: seam 0, motion 2.2% PASS, depth PASS L .24/.20/.16, values .181 (2/5), p99 .62, 15 màu, thumb .070, flicker 1, band 3, orphans 1.8%, silhouette 2.1; rings 0, 1 nguồn sáng PASS. scene_v2.py 103 dòng (v1 167).
Yếu thật: values vẫn 2/5 và p99 .62 (đèn nhỏ), 3 dải ngang còn (hàng 134/172/185 master), cọc sàn đều (pier.pier chưa có gap ngẫu nhiên), halo xanh lạnh khá to.
Đề xuất toolsmith: pier.pier(post_gap=(9,15) ngẫu nhiên + chiều dài cọc lệch); sky.stars không có màu mood mặc định (mặc định tên house); props.lamp_post đầu 3x2 quá nhỏ cho đèn lồng -> thêm lantern(c,x,y,w,h) có chụp+khung; review: flicker còn 1 px không chỉ vị trí.
