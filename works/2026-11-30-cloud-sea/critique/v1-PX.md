# cloud-sea v1 — Thợ pixel (PX)

**Điểm: 6/10.** Bảng màu, lớp xa–gần và vòng lặp làm sạch, nhưng mây dựng bằng nét 1 px (viền vòng cung, gạch ngang rời) và trời có dải thẳng tắp kèm gạch đều như đường quét, nên ở 1x trông như vẽ nét chứ không ra khối. Clip mẫu núi–mây (hàng 2, cột 1) có mây là khối 3–4 sắc, không có viền.

## 3 lỗi nặng nhất
1. **Mây là nét viền, không phải khối** (toàn biển mây y 150–320; nặng nhất ở 2 hàng đáy y 255–320 trên cả bề ngang, cụm (20–110, 265–300), (180–300, 265–320), và cụm tháp mây phải (270–310, 185–215)).
   - Vì sao sai: mỗi bán cầu có vòng cung sáng 1 px chạy từ đỉnh xuống tận hai sườn, nên thành bong bóng có viền. Vòng của mây sau cắt qua thân mây trước (vòng lồng vòng ở (285–310, 190–210) thành pillow đồng tâm). Thân mây gần như 1 màu phẳng. Vi phạm recipes §1 ("3–4 sắc… **không viền ngoài**", viền sáng chỉ ở phía nguồn sáng) và cinematic §7 (viền trên 1 px + thân giữa + dải bóng đáy 2–3 px đè lên đỉnh hàng sau). Thêm nữa, các **gạch ngang 1 px rời, không có thân bên dưới** nằm lơ lửng: (198–233, 175) màu cam, (195–240, 185), (162–212, 259), (230–300, 199). Ở 1x chúng đọc như lỗi vẽ.
   - Sửa trong `cloud_row`:
     - (a) Viền chỉ vẽ ở pháp tuyến hướng lên (ny < −0.5, tức khoảng 120° trên đỉnh), dày 2 px ở nửa quay về mặt trời (x < 206 thì sườn phải, x > 206 thì sườn trái), 1 px ở nửa kia, rồi tắt hẳn dưới "xích đạo".
     - (b) Vẽ viền từng cụm TRƯỚC, rồi để thân mây hàng gần hơn che lên (mask theo thứ tự hàng), để không vòng nào cắt qua thân mây khác.
     - (c) Thêm 1 sắc giữa: dải 2–3 px ngay dưới viền, mép dưới gồ ghề (đoạn 2–5 px), để ra khối.
     - (d) Xoá mọi đoạn viền hoặc gạch ngang có < 2 px thân mây ngay bên dưới (lọc: run ngang của màu viền mà hàng y+1 là màu trời hoặc màu hàng xa).
2. **Trời: dải thẳng tắp + gạch đều như đường quét, mặt trời là đồng xu có viền** (y 0–70 cả bề ngang; mặt trời (206,145) r10; quầng (150–270, 110–150)).
   - Vì sao sai:
     - Ranh giới dải là các đường ngang chạy suốt 320 px (y≈4, 7, 12, 37, 40, 60). Mây ti là chuỗi gạch "2 px sáng, 1 px trống" lặp tuần hoàn (`STRIPE`/`quant_rows`), ra hiệu ứng mã Morse/scanline. Ở bản 9:16, dải này chiếm 22% khung. `review` đếm được **19 điểm banding (16:9), 26 (9:16)** (warn > 4), ví dụ ở master (200,139), (212,149), (73,167).
     - Mặt trời có 1 vòng cam 1 px bao quanh đĩa sáng, tức kiểu "khoanh tròn" nghiệp dư. Thêm 2–3 vạch tím ngang cắt ngang đĩa ở y≈141–143 thẳng đều như vạch kẻ.
     - Recipes §0 và §1: ranh giới dải dùng mép răng cưa không đều, đoạn 3–9 px, hoặc dither 2 hàng. Quầng là 2–3 vòng **tô đặc**, mỗi vòng rộng thêm 3–5 px.
   - Sửa:
     - (a) Dời mép mỗi dải bằng nhiễu 1D theo x (biên độ ±1–2 hàng, đoạn 3–9 px) hoặc Bayer 2×2 trên 2 hàng tại mép.
     - (b) Mây ti làm thành cụm dài 4–14 px, dày 1–2 hàng, khoảng cách ngẫu nhiên theo seed, đầu cụm vuốt nhọn. Bỏ khe 1 px tuần hoàn.
     - (c) Mặt trời: bỏ vòng viền. Lõi gần trắng r≈8, rồi 1 vòng đặc amber rộng 2 px (L ≈ 0.80, C ≈ 0.15), rồi quầng peach. Giữ tối đa 2 sợi mây qua đĩa, mỗi sợi thon dần (ngắn đi 1 px mỗi đầu), màu tối hơn đĩa ≥ 0.15 L.
3. **Lớp núi giữa bị nát, khối chữ nhật, pixel mồ côi** (núi tím trái (0–60, 140–200), nhóm xa phải (275–320, 118–160), núi chàm phải (265–300, 160–185)).
   - Vì sao sai:
     - Mặt bóng là những khối chữ nhật cạnh đứng, ví dụ cột (41–46, 148–165) và (5–12, 145–160). Đây là tàn dư Voronoi spines mà v1 chưa dọn hết ở lớp giữa. Recipes §5 yêu cầu bậc 45°/90° theo đường sống núi.
     - Sợi sương/mây cùng giá trị L cắt chéo xuyên qua núi, nên mất silhouette.
     - Mồ côi 4-hướng do tôi đo là **553 px (0.54%)**, dồn ở ô (0–80, 160–240) với 68+41+43 px và ô (280–320, 120–160) với 35 px. `review` báo 0.26% vì đếm cả láng giềng chéo, nên con số đó che mất cụm nhiễu này.
   - Sửa:
     - (a) Lớp giữa chỉ 2–3 màu (cinematic §5: L TB ≈ 0.28, silhouette rõ), mặt sáng/tối chia theo `cone_owner` như núi xa. Cấm cột chữ nhật: mọi mép dọc dài > 4 px phải có bậc.
     - (b) Mây trước núi giữa không xuyên qua núi. Chỉ dùng 1 đường sương 1–2 px tại chân núi (cinematic §7).
     - (c) Chạy `despeckle` theo 4-hướng (không tính chéo) cho lớp giữa, đổi pixel mồ côi sang màu đa số quanh nó.

## Lỗi phụ (sửa nếu kịp)
- **Chuyển động giật:** 23/96 khung gần đứng yên (≤ 20 px đổi, tức 0.03% của 16:9), xen với khung 1100–1244 px, nên pulse = 3.24 (warn > 3). Nguyên nhân: các hàng ping-pong đổi chiều và bước 1 px cùng lúc. Sửa: lệch pha từng hàng (bội số 96/7 khung), dùng chuyển động gần tam giác (tốc độ đều) thay vì sin, để mỗi khung có 1–3 hàng bước. Chỉ có 2 chu kỳ (48 và 96), trong khi ladder cần ≥ 3: cho chim hoặc wisp chu kỳ 32.
- **Người lữ hành (124–130, 220–231)** là khối đen 3 px, không có viền sáng phía mặt trời. Thêm 1 px rim (s-peach) ở mép phải đầu và vai (cinematic §3). Thông 1 px khe giữa hai chân để đọc ra người.

## Điểm mạnh nên giữ
- Núi xa chính (40–170, 75–150): 2 mặt sáng/tối rõ theo đường sống, sườn bất đối xứng, có đỉnh chủ đạo. Đây là lớp sạch nhất.
- Silhouette rặng thông trái (0–170, 205–290): răng cưa thông đọc tốt, gần đen, mép cliff dứt khoát.
- Vòng lặp: seam 0, flicker 0, MP4 PSNR 44 dB (> 38), motion 0.67% (< 6%).

## Số đo lại (16:9, `review(...,'cinematic', mood='day')` + numpy; mục tiêu ngày/hoàng hôn §2)
| Chỉ số | Đo | Mục tiêu | |
|---|---|---|---|
| Màu ≥ 0.2% | 30 (master 29) | 32–48 | warn |
| % L < 0.25 | 10.5% | 3–10% | warn nhẹ |
| L p05 / median / p99 | 0.131 / 0.479 / 0.871 | sàn ≥ 0.10; p99 0.85–1.0 | pass |
| Họ màu 90° | 0.916 | ≥ 0.80 | pass |
| Nhấn: diện tích / C / L | 1.01% / 0.12 / 0.753 | 0.2–1% / 0.14–0.20 / 0.6–0.9 | warn (C thấp) |
| Nhấn − median L | +0.274 | ≥ +0.35 | warn |
| Lệch hue nhấn | 87° | < 30 hoặc > 100 | warn |
| Focal contrast | 0.302 | ≥ 0.35 | warn |
| Banding hotspots | 19 (9:16: 26) | ≤ 4 | warn |
| Mồ côi (review / 4-hướng) | 0.26% / 0.54% | < 0.5% | lệch định nghĩa |
| Motion TB / max / pulse | 0.67% / 2.16% / 3.24 | ≤ 6% / pulse ≤ 3 | pulse warn |
| Seam / flicker / PSNR | 0 / 0 / 44 dB | 0 / 0 / > 38 | pass |

Ghi chú: phần nhấn (C ≥ 0.1) chủ yếu là vòng viền cam 1 px cùng các gạch glint, nên C và L thấp. Sửa lỗi 2(c) (vòng đặc amber L .80, C .15) sẽ kéo accent C, accent ΔL và focal contrast lên cùng lúc.
