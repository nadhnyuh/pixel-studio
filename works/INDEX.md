# Chỉ mục works/ (cảnh mẫu)
Chọn cảnh mẫu gần nhất: lọc cùng mood và bảng màu trước, rồi lấy dòng có điểm cao nhất (điểm = phê bình mới nhất trong `critique/`); "template lớn" là scene.py >300 dòng, mở đầu bằng cách copy phần `parts/` và `fx/` đã import.
Cột "parts/fx chính" lấy từ import của scene.py; "chưa chấm" = không có file trong `critique/`.

| slug | mood | bảng màu | parts/fx chính | điểm gần nhất | template? |
|---|---|---|---|---|---|
| 2026-11-29-rainy-desk | đêm mưa ấm, lofi yên tĩnh | house | parts: light (WARM, glow), sky (sky, stars), trees (treeline), weather (rain) | chưa chấm | không (195 dòng) |
| 2026-11-29-summer-field | ngày hè pastel, quê nhà | house | parts: clouds (cloud_bank, cumulus), house (house, smoke), land (flowers, grass_texture, grass_tufts, hill, path), mountains (haze_band, mountain_range), sky, trees (pine_tree, round_tree, treeline) | chưa chấm | không (127 dòng) |
| 2026-11-30-cloud-sea | hoàng hôn vàng (golden hour), núi và biển mây | cloud-sea (OKLCh tự dựng trong scene) | fx: cycle (CycleSpec, add_cycle_slots, apply_cycles) | 6/10 (v3) | template lớn (884 dòng) |
| 2026-11-30-neon-alley | đêm mưa neon, hẻm châu Á | neon-alley (OKLCh tự dựng trong scene) | fx: CycleSpec, RampMap, add_cycle_slots, apply_cycles, apply_field, check_loop, reflection, toward_lut, cone, rim_light | 5/10 (v3) | template lớn (981 dòng) |
| 2026-11-30-payday-meme | meme pastel, buồn cười | house | parts: mascots (bao), sky (sky), props (winged_coin, wallet, floor_boards, contact_shadow) | chưa chấm | không (66 dòng; viết lại bằng props, ảnh y hệt 0 px khác) |
| 2026-11-30-snow-lamp | đêm tuyết xanh sâu, một ánh đèn | snow-lamp (tự dựng trong scene) | fx: CycleSpec, RampMap, add_cycle_slots, apply_cycles, apply_field, check_loop, fog_layer, quantise, radial; animate: loop_seam_score | 5/10 (v3) | template lớn (744 dòng) |
| 2026-12-01-test-pier-lantern | đêm cảng, một đèn lồng (cảnh thử) | mood-night-blue-snow | fx: light_pool, light_ramp, fog_layer, fog_ramp, reflection, vignette, dark_ramp; parts: pier, reeds, weather; review | 6.5/10 (v2) | không (167 dòng) |
