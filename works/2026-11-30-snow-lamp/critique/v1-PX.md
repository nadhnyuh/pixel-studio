# snow-lamp v1: phê bình Thợ pixel (PX)

## 1. Điểm: 6/10
Bản này đạt mọi chỉ tiêu §2, loop khít, không flicker. Nhưng tay nghề pixel chưa tới: vũng sáng và quầng đèn là các vòng đồng tâm phẳng (trông như bia bắn), tuyết gần như không thấy trên điện thoại, còn các mảng lớn bị banding thẳng như kẻ thước. (Tâm đèn trong code là LAMP = (200,127), không phải (208,128) như `brief.md` ghi.)

## 2. Ba lỗi nặng nhất

**L1. Vũng sáng và quầng đèn bị "bia bắn" (pillow/bullseye), vòng ngoài đục bùn.** Vị trí: vũng x150–258, y216–243; quầng x180–220, y107–147.
- Vì sao sai:
  - Vũng là 4 elip đồng tâm n9→w0→w1→w2→w3. Mỗi dải dày đều 6–10 px, và mép ngoài là một vòng checker 2 px đều khắp chu vi. Đây là lỗi pillow và banding (recipes §13 #1–2).
  - w0 có L0.45 nhưng C chỉ 0.023 (gần xám, h309), nhảy +0.13 so với n9. Pha xanh với cam ra vòng xám màu bùn chứ không ra tuyết được rọi.
  - w3 (L0.79) phủ một mảng lớn quanh chân cột, sáng ngang kính đèn a2 (L0.80). Vì vậy chỉ 9% (master) / 16% (16:9) pixel sáng nhất nằm ở đèn, chỉ tiêu ≥60% (focal_light).
  - Quầng là hình tròn r = 20 tuyệt đối, chỉ có 2 tông phẳng n6/hh0 cộng một viền checker, nên trông như miếng dán.
- Sửa:
  - (a) Bán kính mỗi vòng cộng nhiễu 1D theo góc, ±2 px, 6–10 thùy, mỗi vòng một seed, để các mép không song song. (b) Bỏ vòng checker: mép xa và hai bên dùng Bayer 4×4 25→50→75 trên 3 hàng, mép trước (y≈240) để cứng.
  - (c) Thay w0 bằng tuyết ấm có chroma (≈L0.40 C≥0.05 h20–40), hoặc bỏ hẳn bước này và đi n9→w1.
  - (d) Lõi vũng tối đa là w2 (L0.66); w3 chỉ cho ≤30 px sát chân cột và các glint. (e) Thêm 3–5 gờ tuyết 5×2 trong vũng: đỉnh hướng đèn +1 bậc, sườn khuất v1. Khi đó vũng là mặt tuyết chứ không phải đĩa sơn.
  - Quầng: kéo cao hơn rộng (ry ≈ 1.2rx), mép ngoài chỉ Bayer 25% lên 1 bậc so với trời (cinematic §2), vùng hh0 thu lại r ≤ 8 quanh kính.

**L2. Tuyết rơi quá yếu, và hạt "lit" ấm bay ngoài vùng sáng thành mưa tàn lửa.** Vị trí: toàn trời; cột hạt ấm x≈180–225, y148–205.
- Vì sao sai:
  - Chuyển động chỉ 1.29% pixel/khung (trời 1.27%, đất 0.63%). Dưới 3% là đọc như ảnh tĩnh (cinematic §9).
  - Hạt trên trời chỉ hơn nền +0.059 L (trung vị) trên nền L 0.12–0.16, nên ở ×6 trên điện thoại gần như vô hình. Lớp near chỉ có 18 chuỗi. Clip mẫu tuyết đèn lấy chính hạt tuyết làm chuyển động chủ đạo.
  - 59% pixel hạt ấm nằm ngoài `halo_k`, rơi trong không khí không được vẽ sáng (cone_f không hiện thành hình), nên đọc như tia lửa rơi từ đèn. Đây là lỗi logic sáng (cinematic §2: hạt chỉ ấm *trong* quầng).
- Sửa:
  - Tăng lift theo lớp: far 3→5 bậc (dL ≥ +0.08), mid 5→7 (dL ≥ +0.15), near tăng 18→30 chuỗi với lõi n12–n13 (L ≥ 0.45). Mục tiêu motion 3–6%.
  - Lớp lit, chọn một: vẽ hẳn nón sáng trong không khí (cone_f > 0.3 lên 1 bậc, Bayer 25–50%, từ kính y133 xoè xuống mép vũng y216); hoặc chỉ tô ấm khi `halo_k > 0` hay `cone_f > 0.45`, ngoài đó dùng LUT ambient.

**L3. Kết cấu đặt ngược chỗ: mảng lớn phẳng và có banding, chi tiết nhỏ thì nhiễu.** Vị trí: trời và nền đất toàn chiều ngang; cây TL x0–110, y0–110; dải cây xa y100–188.
- Vì sao sai:
  - Trời có ranh màu thẳng phủ ≥70% chiều ngang tại y44 / 88 / 150 / 170. Ba ranh y88, 150, 170 nằm trong bản 16:9 và thấy rõ thành sọc.
  - Đất có ranh thẳng tại y210 / 240 / 269 / 292; riêng y269 phủ 100% chiều ngang.
  - Tiền cảnh y250–320 có mật độ cạnh 0.077 = 0.35× trung bình khung (0.222). Đây là 22% master chết, và là 1/4 dưới của bản 9:16.
  - Ngược lại, pixel mồ côi ở cây TL là 3.0% và ở dải cây xa là 4.0% (chỉ tiêu <0.5%). Tuyết trên cành là chấm 1 px đứt quãng (keep 0.85), nên đọc thành lốm đốm chứ không thành mũ tuyết (recipes §9).
  - Banding còn có hotspot ở cụm cành chéo song song (43,88), (41,91), (38,95).
- Sửa:
  - Ranh trời: dither Bayer 2–4 hàng, hoặc mép sin biên độ 1–2 px, bước sóng 40–80 px. Ranh đất: uốn theo gờ tuyết, đỉnh n9 sáng, chân v1 bóng.
  - Tiền cảnh: thêm 2–3 sống tuyết. Thêm một chuỗi dấu chân (cặp 2×1 px v1, khoảng cách co dần 10→3 px) từ (110,318) tới chân người (150,208), vừa làm đường dẫn mắt vừa làm texture.
  - Mũ tuyết cành: chỉ giữ đoạn liên tục ≥2 px (keep = 1 trên đoạn ≥3 px, bỏ chấm lẻ), chạy bộ lọc mồ côi (recipes §0) trên lớp cây xa, tránh cành chéo song song cùng độ dài.

## 3. Điểm mạnh nên giữ
- Loop khít tuyệt đối (seam 0), flicker 0, MP4 PSNR 44 dB (>38). Glint dùng colour-cycling với chu kỳ lệch nhau 8/12/16, đúng kỹ thuật.
- Kỷ luật bảng màu: một họ màu 0.965, đúng 1 nguồn sáng, đáy L0.10 an toàn cho H.264, bóng có màu (C ≈ 0.04).
- Cụm kính đèn sạch: lõi a3 là một sọc đứng có a1 hai bên. Ghế có bóng tiếp đất v1 (y219–225) nên không bị lơ lửng.

## 4. Số đo lại (tự chạy `review(...,'cinematic', mood='night')` trên khung render; bản v1 tự báo dùng kind='scene')
| Chỉ số | 16:9 loop | Master | Chỉ tiêu | |
|---|---|---|---|---|
| L<0.25 / L<0.40 | 74.5% / 95.5% | 85.6% / 97.5% | ≥60% / ≥85% | đạt |
| p05 / median / p99 | 0.10 / 0.18 / 0.66 | 0.10 / 0.16 / **0.55** | p99 0.65–0.80 | master thấp |
| Màu ≥0.2% | 20 | **17** | 20–30 | master thiếu |
| Họ màu 90° | 0.965 | 0.979 | ≥0.80 | đạt |
| Nhấn: diện tích / C / dL | 0.35% / 0.129 / +0.59 | 0.20% / 0.129 / +0.61 | 0.2–1% / 0.14–0.20 / ≥+0.35 | C hơi thấp |
| focal_light | **0.16** | **0.088** | ≥0.60 | trượt (vũng sáng hơn đèn) |
| Pixel mồ côi (art tĩnh) | — | **1.93%** (cây 3–4%) | <0.5% | trượt |
| Banding hotspot | **31** | 33 | ≤4 | trượt |
| Motion / pulse | **1.29%** / 1.09 | — | 3–6% (≥3% để không đọc như ảnh tĩnh) / ≤3 | quá ít |

## 5. Phản biện vòng trước: không áp dụng (vòng 1).
