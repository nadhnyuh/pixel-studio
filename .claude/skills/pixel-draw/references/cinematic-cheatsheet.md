# Cinematic cheat-sheet (đọc file này THAY cho docs/research — chỉ mở research khi bế tắc)

## Khung
Master vuông 320×320 → `export.crop_master(m,'16x9'|'9x16',focal)` → ×6 = 1920×1080 / 1080×1920.
Tâm điểm + đèn nhấn + vùng chữ nằm trong ô 180×180 giữa. Vùng chữ: dải tối, phẳng (mật độ cạnh ≤0.3× trung bình).

## Chỉ tiêu (review(frames,'cinematic') tự đo — tin số, chỉ nhìn ảnh khi số đã đạt)
| | Đêm | Ngày/hoàng hôn |
|---|---|---|
| % px L<0.25 | ≥60% | 3–10% |
| p99 L | 0.65–0.80 | ~0.94 |
| Sàn tối | ~0.09–0.10 | — |
| Số màu | ~24 (+ô cycling) | ~40 |
- Đúng **1** nguồn sáng nhấn: 0.2–1% diện tích, C≈0.16, sáng hơn trung vị ≥+0.35 L, ấm (h 20–75) trên nền lạnh (h 240–275). Không gì khác sáng bằng nó.
- ≥80% chroma trong 1 cung hue 90°.
- Camera đứng yên; 1–6% pixel đổi mỗi khung (dưới ~2% = trông như ảnh tĩnh trên điện thoại); loop 96 khung @12fps, seam 0.

## Công cụ (xem api-cheatsheet.md)
Bảng màu `mood-*`; `studio.fx`: light_pool, cone, god_rays, rim_light, fog_layer, depth_fog, reflection, vignette; colour cycling `add_cycle_slots`/`CycleSpec`. Blend LUT không bao giờ đụng ô cycling.

## Mẫu cảnh có sẵn — COPY rồi sửa, đừng viết từ đầu
- Đêm + đèn đơn, tuyết: `works/2026-11-30-snow-lamp/scene.py`
- Hoàng hôn, núi, biển mây: `works/2026-11-30-cloud-sea/scene.py`
- Hẻm phố mưa, neon, phối cảnh 1 điểm (z-buffer), xe máy: `works/2026-11-30-neon-alley/scene.py`
