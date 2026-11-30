# snow-lamp v1: phê bình của Giám đốc nghệ thuật (AD)

## Điểm: 6/10
Màu đúng kỷ luật, khung đóng tốt và đọc được ở cỡ điện thoại. Nhưng tuyết đang thành sương xám chì: dải sáng tối quá dẹt, quầng đèn là cái đĩa nhỏ, vũng sáng đục màu bùn. Câu chuyện "người đi ngang qua ánh đèn" chưa kể ra được. Bản 9:16 bỏ chết 1/4 dưới khung.

## 3 lỗi nặng nhất (toạ độ trên master 320×320)
**1. Tuyết không ra tuyết vì dải giá trị bị dẹt.** Lỗi ở mặt đất y 190–320 và ở tuyết trên cành (y 0–120, x 0–90 / 230–320).
- Vì sao sai: `values` p95−p5 = 0.27 (FAIL, cần ≥0.45). Master p99 = 0.55 (chỉ tiêu 0.65–0.80). Ngoài vũng sáng, mặt đất có p95 = 0.32, trong khi trời 0.13–0.16, nên tuyết chỉ sáng hơn trời khoảng 0.15 và đọc như sương mù xám. Tuyết trên cành (hàng 0–70) có p99 L = 0.22, tức vô hình, dù brief ghi "branches hold snow". Shadow C = 0.039, nằm ở đáy khoảng 0.04–0.06, nên đêm ngả xám chứ không xanh. Công thức #2 (ref-study §4) cho tuyết **xanh**, ramp lên tới L .70 với C .05–.10.
- Sửa:
  (a) Thêm 2 bậc lạnh sáng vào ramp `n`: L .45 và L .55, C .07, h 245. Chỉ dùng cho viền đỉnh 1–2 px của các gò tuyết hướng lên trời (gò y 196–212 và mép gò y 238–250) và cho lớp tuyết 1 px trên mặt trên của cành, ở cây khung và cây xa y 20–170.
  (b) Nâng C của ramp nền lên 0.05–0.07 (h 270→245) cho trời và tuyết bóng.
  (c) Giữ nguyên thứ tự chiều sâu đang đúng: đồng tuyết 0.29 → tuyết gần 0.24 → tiền cảnh 0.17.
  Kiểm lại: `values` ≥0.40, p99 master ≥0.65, dark_share 16:9 vẫn ≥65% (đang 74.5%, còn dư).

**2. Logic ánh sáng của đèn vỡ.** Lỗi ở quầng quanh (200,127), cột hạt ấm x 190–215 / y 135–214, và vũng sáng x 151–250 / y 215–237.
- Vì sao sai:
  - Quầng chỉ là đĩa r≈16, cao hơn trời có +0.04 L, mép đĩa thấy rõ ở thumbnail 80×45. Ref-study §3 nói "không dùng đĩa glow tròn". Cinematic §2 nói trong tuyết quầng phải 8–12× bóng đèn, tức r 35–50.
  - Hạt ấm chỉ rơi trong một cột hẹp dọc cột đèn nên đọc như **tàn lửa hoặc tia hàn rơi**, không ra tuyết bay trong nón sáng.
  - Vũng sáng thành bia bắn 3 vòng. Hai vòng ngoài màu be xám (L .55 C .050 h62 và L .66 C .068 h74, khoảng 830 px) trông như bùn. Accent C TB đo được 0.129, dưới mức 0.14–0.20.
  - Ghế không đổ bóng lên vũng, nên vũng là miếng dán phẳng.
- Sửa:
  (a) Làm mặt nạ "light volume" = hình tròn r 40 tâm (200,127) hợp với hình thang từ (194–206, 134) loe xuống (150–250, 226). Chỉ nâng +1 bậc trên màu trời và dither 2 px ở mép, không vẽ vòng thứ 2. Hạt tuyết bên trong mặt nạ dùng màu ấm, bên ngoài dùng màu lạnh, vì vậy hạt ấm sẽ rải đều cả nón sáng chứ không thành một sợi.
  (b) Vũng sáng: vòng ngoài dùng tuyết lạnh +1 bậc (không pha ấm), chỉ 2 vòng trong là ấm. Lõi đặt C ≥0.15, h 70–80. Giảm ry từ ~11 xuống 8 để mặt đất trông phẳng hơn.
  (c) Bóng ghế: hình bình hành màu tuyết −2 bậc, từ chân ghế (150–186, 226) đổ sang trái-xuống, dài 10–14 px, cắt qua mép trái vũng.

**3. Câu chuyện và bản 9:16 rời rạc.** Lỗi ở người (x 132–146, y 192–208), dải đáy y 250–320, và ô chữ 16:9 (x 110–210, y 148–170).
- Vì sao sai:
  - Người, ghế, đèn xếp thành một hàng ngang ở cùng độ cao (y 186–228) như dãy đồ vật. Người đứng ngoài vũng, không có gì nối với ánh đèn, nên không đọc ra "đi ngang qua ánh đèn rồi rời đi".
  - Ở bản 9:16, 70 hàng dưới chỉ là 3 dải tối phẳng cộng một bụi cỏ lạc ở (30–45, 280–295). Khoảng 25% khung chết, không có khung hay đường dẫn mắt (ref-study §8: 70 hàng dưới phải là tiền cảnh).
  - Ô chữ 16:9 nằm đè lên hàng cây xa được dither dày: mật độ cạnh 0.145 = 0.61× trung bình, trong khi chỉ tiêu §6 là ≤0.3×.
- Sửa:
  (a) Vẽ vệt dấu chân: cặp chấm 1 px màu tuyết −2 bậc, khoảng cách 5 px ở gần (y 300) thu dần còn 3 px ở xa. Vệt cong từ (178,318) qua mép trái vũng (160,236) tới chân người (139,209). Vệt này vừa là đường dẫn mắt đáy → người → đèn trong cả 2 crop, vừa kể chuyện "vừa đi qua đèn".
  (b) Thêm viền ấm 1 px (hh0/hh1) ở mép phải tán dù và vai, tức cạnh hướng về đèn (x 143–145, y 192–197).
  (c) Xoá bụi cỏ lạc, thay bằng một mép gò tuyết tiền cảnh gần đen (L ≤0.12) có viền lạnh 1 px, chiếm y 290–320, để đóng khung đáy 9:16.
  (d) Trong ô x 110–210, y 146–172, hàng cây xa chỉ giữ hình (tối đa 2 màu, không cành, không dither), theo cinematic §5 "far = shape only".

## Điểm mạnh nên giữ
- Kỷ luật màu: dominant 0.97 ở h 265, đúng 1 nguồn sáng, accent lệch 173°, hichroma 0.35%. Không được phá khi nâng C.
- Khung cây tối 2 bên (trunk L ~0.12–0.15) cộng chân trời thấp tạo được T6/T7. Thumbnail đọc ngay ra đèn và vũng.
- Bóng người L 0.10 trên tuyết 0.32 (Δ0.22) tách rõ. Nửa ghế gần đèn sáng ấm hơn, đúng hướng.

## Số đo lại (studio.review 'cinematic' + cinematic_stats, 96 khung)
| Chỉ số | Chỉ tiêu | master | 16:9 | 9:16 |
|---|---|---|---|---|
| L<0.25 | ≥60% | 85.6% | 74.5% | 83.6% |
| p05 / med / p99 | ~.09 / ~.19 / .65–.80 | .10/.16/**.55** | .10/.18/.66 | .12/.18/.66 |
| values p95−p5 | ≥0.45 | — | **0.27 FAIL** | **0.25** |
| màu ≥0.2% | 20–30 | 17 | 20 | **19** |
| họ màu 90° | ≥0.80 | 0.98 | 0.97 | 0.97 |
| accent diện tích / C / dL | 0.2–1% / .14–.20 / ≥.35 | 0.20% / **.129** / .61 | 0.35% / **.129** / .59 | như 16:9 |
| focal_light (top1% trong đèn) | ≥60% | **9%** | **16%** | **16%** |
| thumbnail dL | >0.15 | — | **0.131** | **0.121** |
| chuyển động px/khung | <6% (≥3% để không đọc như ảnh tĩnh, §9) | 1.05% | 1.29% | 1.27% |
| mép text zone / TB | ≤0.3× | — | **0.61×** | 0.67× |

Ghi chú: `review.txt` của hoạ sĩ chạy `kind='scene'` nên thiếu nhóm chỉ tiêu §2, từ vòng sau phải chạy `'cinematic'`. Chuyển động 1.3% do tuyết quá thưa, quá mờ, ở cỡ điện thoại gần như không thấy rơi: thêm hạt gần 2×2 sáng hơn 1 bậc (vẫn <6%). focal_light thấp vì hạt sáng rải khắp khung, lỗi 2(a) sẽ kéo lên. IP: clip mẫu có cảnh đèn + mái che + ghế + cây trần trên tuyết xanh; bố cục hiện đã khác (đèn lệch phải, vũng sáng, người), đừng thêm mái che hay bão hạt sáng dày.

## Phản biện vòng trước: không áp dụng (v1).
