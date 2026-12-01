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

## make-post (chạy thử, không đăng) — 2026-11-30
Thời gian (date -u): bắt đầu 14:52:42; ipguard 14:53:15; render 14:53:27→14:53:45 (17.7 s); ffprobe 14:53:47; phiên tạm dừng, tiếp tục 19:53:57 (khoảng trống do hạn mức, không tính vào làm việc).
Lệnh đã chạy:
1. Đọc brief.md, final/review.txt, notes.md; kiểm tra kích thước master/16x9/9x16 (320², 1920×1080, 1080×1920).
2. Viết final/caption.md (on-image text, caption EN, 5 hashtag, không CTA, Sound none).
3. `python3 -m studio.ipguard works/<w>/brief.md works/<w>/final/caption.md` → exit 0. On-image text qua `printf ... > tmp` rồi ipguard file (xoá tmp). Slug qua `printf ... | python3 -m studio.ipguard -` → exit 0.
4. `python3 works/<w>/final/make_post.py` (script mới, import `scene_v2`) → 96 frame, seam 0.0, ra loop_16x9.mp4, post.mp4, post_notext.mp4, cover.png, preview_safezone.png.
5. ffprobe: loop_16x9.mp4 1920×1080 24/1 8.0 s (không đổi so với bản git); post.mp4 1080×1920 24/1 8.0 s 591 KB; post_notext.mp4 1080×1920 24/1 8.0 s 587 KB; cover.png 1080×1920; preview_safezone.png 1080×1920.
6. Đọc preview_safezone.png: chữ và tiêu điểm đèn nằm trong SAFE_BOX; không có chi tiết quan trọng dưới nút bên phải hay khu caption dưới.

Checklist (make-post reference):
[x] ipguard clean (brief, caption, on-image text, slug)
[x] asset gốc, caption mới (không đăng lại loop cũ) — ghi chú: đây là cảnh THỬ, AD chưa đạt 8/10
[x] hook đọc được ở frame 0 (không fade-in)
[x] chữ + tiêu điểm trong SAFE_BOX 60–936 × 108–1440
[x] glyph đủ (font.missing rỗng, assert trong script); cỡ chữ chưa đo
[x] loop seamless (seam 0.0); MP4 1080×1920 H.264 24 fps, 8 s
[x] đọc được khi tắt tiếng; Sound: none
[ ] AI label — không áp dụng (vẽ bằng code); không chạy AI editor
[ ] branded content — không áp dụng (không có deal)
[x] bản không chữ đã lưu (post_notext.mp4)

Lỗi / chỗ skill mơ hồ hoặc sai (ghi, không sửa skill):
- Bước 4 snippet: `save_mp4(tall, ..., scale=6)` sai. compose_vertical đã trả 1080×1920, scale=6 sẽ phóng ~6× thành ~6480×11520. Đã dùng scale=1.
- Bước 4 hard-code `from ../scene.py`. Work này có scene.py (v1) và scene_v2.py (bản v2 đã render final/). Skill không nói chọn scene nào; đã import scene_v2.
- Snippet dùng `LOOP`, `TEXT`, `FINAL`, `R` không định nghĩa; `render_loop(scene, LOOP, 12)` không nói LOOP lấy ở đâu (đã lấy từ scene_v2).
- Bước 4 nói crop_master 16:9 → 1920×1080, nhưng docstring crop_master trả 320×180 ở 1x (phóng ở save_mp4 scale=6). Không rõ bước nào.
- Bước 3 ipguard: skill yêu cầu soát on-image text nhưng không nói cách truyền text. Dùng `-` (stdin) chạy được nhưng không có trong skill.
- Điều kiện đầu vào "work đã qua pixel-draw review": skill không kiểm tra. Work này final/review.txt ghi AD 6.5/10 (<8), brief ghi "người dùng quyết"; skill vẫn cho chạy. Cần rule rõ: dừng khi chưa qua review hay chỉ cảnh thử.
- Bước 7 nói commit cover/PNG và MP4 nếu <~5 MB; không nói có commit loop_16x9.mp4 (đã có trong git) không.
- Lệnh `--final` của scene_v2 vẫn ghi lại loop_16x9.mp4 trong final/, nên make_post và scene_v2 có thể cùng ghi một file; không có quy ước.

## v3 — scene_v3.py (đổi hướng theo critique/v4.md + calibration), bắt đầu 19:56 UTC 2026-11-30
Đã đọc: critique/v4, calibration, docs/references sun/depth/water-reflection/person-in-snow, lessons, cheatsheets. final/ cũ chuyển vào final/v1, final/v2 (make_post.py trong v2 import scene_v2 theo đường dẫn cũ, cần sửa nếu chạy lại).
Đổi: (1) người ngồi cuối cầu tàu x164 (~14px, lamp 50px; bóng đổ trái trên sàn, viền sáng key_1/key_2 phía đèn, khăn acc_0 phấp phới); (2) trăng khối 4 sắc + 4 đám mây khối (lạnh) + đèn ấm; (3) trời 7 bậc, nước gradient + gợn; (4) halo_off không đồng tâm 4 dải lệch tâm, streak2 dài 78px đứt quãng; (5) 4 cụm lau lean khác nhau, đá tiền cảnh có texture.
round 1: before v2 (8 warn/0 fail, values .181 2/5, thumb .070, colors 15, p99 .62, motion 2.2%, band 3, depth PASS, dark 81%) → after dựng lần đầu (12 warn/0 fail, values .302 3/5, thumb .086, colors 18, p99 .63, motion 1.7%, band 14, depth WARN, dark 48.5%): warn tăng nhưng values/thumb/colors tốt hơn.
round 2: before 12 warn → after 10 warn/0 fail (bỏ khối tối reflection(), trời/nước tối hơn ở chân trời → dark_share PASS, depth PASS; moon tối hơn để đèn vẫn là sáng nhất; halo trăng 2 vòng; values .302, thumb .083, colors 17, p99 .63, motion 1.5%, band 18, straight_band 3).
round 3: before 10 warn → thử sky/nước bằng gradient nhiễu (không dither chu kỳ): banding 18→10 nhưng orphans FAIL .026, specks/elbows WARN, values .263 → 11 warn/1 fail = KHÔNG cải thiện, DỪNG, hoàn nguyên về vòng 2.
Thử truyền focal= cho review: sinh thêm FAIL thumbnail (hộp 110×62 mostly tối) → bỏ, dùng auto focal như v2 để số so sánh được.
Số cuối v3: seam 0, 10 warn/0 fail: orphans 1.9%, silhouette 1.17, values .302 (3/5), thumbnail .083, banding 18, flicker 1, p99 .63, colors 17, motion 1.5%, straight_band 3. PASS: depth, dark_share, light_sources 1, target_rings 0, outshine 0, hue .98.
Yếu thật: người nhỏ/tối, đọc ở thumbnail kém; values/p99 vẫn <ngưỡng; chuyển động 1.5% (<2%); banding dither quanh trăng/mây; halo đèn hơi hình khối; trăng + mây halo hơi "đốm"; họ màu mới chỉ lạnh + 1 ấm (palette không có ấm trung); đá tiền cảnh vẫn mảng tối lớn.
Đề xuất toolsmith: `fx.grad_irregular` (gradient dọc không chu kỳ, không sinh orphan), `parts.figure.seated(c,x,y,facing,rim_side)`, `parts.sky.moon(c,cx,cy,r)` + `clouds.block_cloud`, `fx.halo_off` (dải lệch tâm), `fx.streak_broken`; review: cho phép `focal=` nhiều hộp/mask thay vì hộp lớn.

## v4 — scene_v4.py (theo critique/v5.md; final/ = v4, v1-v3 trong final/v1..v3)
round 1: before v3 (10 warn/0 fail, values .302, thumb .083, p99 .63, motion 1.5%, band 18, straight_band 3) → after người vào nón đèn x190 (~19px, rim ấm, khăn, bóng), lau cong, halo nhỏ + dither, streak 56px hẹp: 10 warn, values .275, thumb .077, p99 .62, motion 1.55%, band 16, straight 1 (cải thiện nhẹ).
round 2: before 10 warn → after 9 warn (lõi halo acc lớn hơn, fireflies 22, moths 9, ripple nhanh hơn): values .302, thumb .081, motion 1.7%, band 15, straight 1.
round 3: before 9 warn → after 8 warn/0 fail (sương nước trôi x2, sao nháy period 2): motion ≥2% PASS. Thử fog density .4 và sao dày .008 → orphans FAIL 2.0% → hoàn nguyên.
Số cuối: seam 0, 20 pass/8 warn/0 fail: orphans 1.9%, silhouette 1.17, values .302 (3/5), thumb .081, banding 15, p99 .63, colors 17, straight_band 1. depth PASS, motion PASS, mp4 1.0MB.
Yếu thật: người vẫn đọc như khối xám nhỏ ở 1× dù có rim/khăn; silhouette 1.17 không đổi; p99 <.65; halo vẫn hơi "đốm".

## v5 — scene_v5.py = v4 + parts.figure (angler 'fish' seat_h=3, h=34, facing -1, light_dir right, x190); final/ = v5, v4 trong final/v4
round 1: before v4 (8 warn/0 fail, figure_readable chưa đo) → after (h30, màu tối): 9 warn, figure_readable WARN contrast .093 (<.12), boxy fill .85.
round 2: before 9 warn (.093) → coat/hat sáng hơn (mat_2/4, rim acc_1): contrast .105, fill .89 (tương đương, tốt hơn 1 chỉ số).
round 3: before contrast .105 → h34 + coat mat_3/4: contrast .142 PASS phần tương phản, còn boxy (fill .89, head/shoulder .79); 9 warn. Thử pose 'sit': contrast .205 nhưng fill .91 và mất dáng câu cá → hoàn nguyên 'fish'.
Số cuối v5: seam 0, 20 pass/9 warn/0 fail; motion 2.6% PASS; depth PASS; values .302; thumb .082; silhouette 1.17; figure_readable WARN chỉ còn boxy.
Yếu thật: người vẫn hơi khối (bbox gồm cần câu/chân duỗi), thumbnail/silhouette tổng không đổi, p99 .63.

## v6 — scene_v6.py (lượt cuối; sửa đủ 3 lỗi nặng critique/v7); final/ = v6, v5 trong final/v5
Đã sửa: (1) người: áo xanh 3 giá trị (amb_5/8/10) + rim acc_1, khăn acc_0 khối 4x3 + đuôi 2x3 phía đèn, mũ khác sắc áo, đầu bo 4 góc; figures= chỉ ôm thân (183,144,14,24). (2) trăng: 3 vùng tối lệch trái cỡ khác nhau + terminator 1px bên phải, hết chữ thập. (3) góc dưới trái: phản chiếu buồm đứt quãng, thuyền nhỏ + phản chiếu, 3 tảng đá viền lạnh, vệt trăng lăn tăn. Lõi đèn +bậc (p99 vẫn .63). Khung render 24 fps thật (192 frame) để motion đo trên file final không bị chia đôi.
round 1: before v5 (đo 24fps: motion 1.33%, figure boxy fill .89 hộp gồm cần câu) → after 11 warn/0 fail: motion 1.75%, figure contrast .056 (hộp sai vị trí).
round 2: before 11 warn → sửa hộp thân + áo sáng: figure_readable contrast .36 PASS, head/shoulder .69 PASS, còn fill .83 (>.8); 11 warn.
round 3: before 11 warn → ripple t*12, glints t*8, fireflies 34: motion ≥2% PASS → 10 warn/0 fail (flicker 10 mới, orphans 2.0% sát ngưỡng fail).
Số cuối (192 frame, 24 fps): 19 pass/10 warn/0 fail: orphans 1.99%, silhouette 1.17, values .302 (3/5), thumb .083, banding 14, flicker 10, p99 .63, colors 17, straight 1, figure fill .83. depth PASS, motion PASS, mp4 1.3MB.
Yếu thật: silhouette 1.17 và p99 .63 không đổi; người nhỏ (~24px), mũ vẫn xám; orphans sát ngưỡng fail; quầng đèn vẫn đốm; palette chỉ cam + xanh (≥2 họ nhưng không có ấm trung).
