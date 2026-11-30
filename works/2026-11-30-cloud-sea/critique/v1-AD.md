# cloud-sea v1 — Giám đốc nghệ thuật (AD)

**Điểm: 5.5/10.** Màu thống nhất, chuyển động tiết chế, nhưng mặt trời (tiêu điểm) thua đỉnh núi về độ sáng và còn bị vẽ như đồng xu có viền. Cả khung là một "súp" tím giá trị trung bình, chưa có cú đấm sáng tối như cảnh hoàng hôn trong clip mẫu.

## 3 lỗi nặng nhất

**1. Đỉnh núi lớn giành tiêu điểm của mặt trời.** Vị trí: mặt sáng đỉnh (60–140, 80–135) so với mặt trời (206,145).
- Vì sao: mặt sáng của đỉnh có L p95 0.76 trên ~2.2k px. Ngoài hộp mặt trời có 2168 px L>0.75, nhiều hơn chính hộp mặt trời (1507 px). Thu về 80×80 hoặc chuyển xám thì khối sáng to nhất là tam giác núi, còn mặt trời chỉ là một vết mờ. Số đo khớp: thumbnail 0.116–0.131 (cần >0.15), focal_contrast 0.341 (cần ≥0.35), accent_dL 0.274 ở bản 16:9 (cần ≥0.35). Vi phạm ref §3: "tương phản dồn vào điểm nhìn" và "màu ấm chỉ có ở mép mây và sườn quay về mặt trời".
- Sửa: hạ mặt sáng của đỉnh 2 bậc ramp, về L ≈ 0.55–0.60. Chỉ giữ viền 1 px màu đào `#f5a06f`/`#fcd08b` dọc sống núi phía phải (hướng về mặt trời, x 92→140). Mặt khuất về L ≈ 0.45 (`#7b63a3`). Mục tiêu đo: L>0.75 ngoài hộp sun ≤ 600 px, thumbnail ≥ 0.15. Làm tương tự cho cụm đỉnh xa bên phải (250–310, 120–145): bỏ mảng kem, chỉ giữ viền.

**2. Mặt trời vẽ như đồng xu có viền, màu nhấn "đục".** Vị trí: đĩa (196–216, 135–155), vòng cam bao quanh, quầng (150–270, 118–150).
- Vì sao: theo hàng 145, đĩa có L 0.97, vòng cam L 0.79 (**tối hơn** cả hai bên), quầng ngay ngoài L 0.92. Đĩa chỉ trội quầng +0.05, còn vòng cam đọc thành nét outline, đúng lỗi "glow = vòng tròn" ở bậc nghiệp dư (techniques §12, Light logic). Các vạch trời 1 px cắt ngang đĩa ở y ~138 và ~142 làm đĩa trông như bị sọc. Màu nhấn: C 0.12 (cần 0.14–0.20), lệch hue so với họ chủ đạo 87° (cần <30 hoặc >100, review cảnh báo "muddy"). Các gạch cam 1 px nằm ngang trong biển mây (x 150–300, y 165–200) đứng rời rạc, đọc như vết scanline chứ không phải mép mây.
- Sửa: (a) bỏ vòng outline. Đĩa giữ `#fcf2cd`, rồi ra ngoài 2–3 vòng banding cứng, mỗi vòng +3–5 px (recipes §1): `#fcd08b` → `#f5a06f` → `#dd7767`. Mỗi vòng phải tối hơn vòng trong, không có vòng nào tối hơn vòng ngoài nó. (b) Đẩy hue nhấn về vàng hổ phách h ≈ 65–75, C 0.16, để lệch >100° so với 318°. (c) Không cho vạch trời đi qua đĩa: đĩa nằm trên mọi vạch, chỉ 1/3 dưới bị hàng mây xa che. (d) Mỗi gạch cam trong biển mây phải gắn vào đỉnh một vòm mây, tức là viền trên của một cụm. Gạch nào lơ lửng thì xoá. Thêm một "vệt nắng" thẳng đứng trên mây ngay dưới mặt trời (x 196–216, y 155–200): ngắt quãng 2 hàng sáng, 1 hàng nghỉ, khoảng nghỉ dài dần khi xa mặt trời.

**3. Bố cục không chừa được chỗ chữ, bản 9:16 vướng UI.** Vị trí: đỉnh (92,74), vùng chữ trong brief (100–220, 92–122), người (127,229).
- Vì sao: (a) Đỉnh ở y 74, chỉ cách mép trên bản 16:9 (hàng 70) **4 px**: núi gần chạm khung và không còn trời phía trên. (b) Vùng chữ trong brief nằm đè sườn phải của đỉnh (hàng 100: núi sáng kéo tới x 136). Mật độ cạnh của vùng chữ là 1.0× trung bình khung (nửa trái 1.9×), cần ≤0.3×. Nền vùng chữ có L 0.60, p95 0.76, nên chữ serif trắng sẽ chìm (ref §3: vùng chữ phải tối và ít chi tiết). (c) Ở bản 9:16, người đứng ở y 229/320 (≈1374/1920), lọt vào dải caption và UI dưới của TikTok (53–110 px tính từ đáy ở cỡ 180×320, recipes §12). 70 hàng đáy (250–320) chỉ là vòm mây lặp màu trung tính, không có neo tối. Vạch trời gạch đứt ở 60 hàng trên cùng của bản 9:16 trông như lỗi nén.
- Sửa: hạ cả dãy núi xa 22–25 px (đỉnh về khoảng (80,98)) và thu hẹp sườn phải: tại y 112 không vượt x 125. Làm tối trời ở hàng 70–115 xuống L 0.30–0.40 bằng 2–3 dải cứng (`#2b3259`/`#474980`). Dải ấm chỉ bắt đầu từ y ≥118. Vùng chữ mới: master (110–250, 76–112), tức bản 16:9 (110–250, 6–42), khớp techniques §11 "top y 10–44". Nâng mỏm đá và người lên khoảng 25 px (chân người ở y ≈ 204) để vào vùng an toàn của 9:16. Phủ 20–30 hàng đáy master bằng bóng mỏm núi gần hoặc ngọn thông tối (L ≤0.2) cho bản 9:16 có neo tối. Ở 70 hàng trên, gộp các vạch gạch đứt thành 1–2 dải liền.

## Giữ lại
- Một họ màu tím 318° chiếm 0.95 chroma. Bóng có màu (shadow C 0.052). Đây là nền mood đúng công thức 5.
- Câu chuyện có hướng: người nhỏ trên mỏm tối nhìn về phía mặt trời theo đường chéo trái-dưới → phải-giữa (T5).
- Chuyển động tiết chế: trung bình 0.67% px mỗi khung, chỉ biển mây và sương trôi, tiền cảnh đứng yên, loop_seam 0.

## Số đo của tôi (`cinematic_stats`, mood=day, đo trên PNG final; crop khớp master)
| Chỉ số | master | 16:9 | 9:16 | Chỉ tiêu (ngày) |
|---|---|---|---|---|
| % L<0.25 | 9.5% | 10.5% ⚠ | 7.4% | 3–10% |
| L trung vị / p99 | 0.41 / 0.86 | 0.48 / 0.87 | 0.42 / 0.87 | ~0.62 / 0.85–1.0 |
| Số màu ≥0.2% | 29 ⚠ | 30 ⚠ | 30 ⚠ | 32–48 |
| Họ màu 90° | 0.95 | 0.92 | 0.93 | ≥0.80 |
| % C>0.12 | 0.3% | 0.5% | 0.5% | ≤15% (tham khảo 10%: tranh nhạt) |
| Nhấn: diện tích / C / L | 0.57% / 0.12 / 0.75 | 1.01% ⚠ / 0.12 | 0.95% / 0.12 | 0.2–1% / 0.14–0.20 / 0.6–0.9 |
| L nhấn − L nền | 0.34 ⚠ | 0.27 ⚠ | 0.34 ⚠ | ≥0.35 |
| Hue nhấn vs họ | 87° ⚠ | 87° ⚠ | 88° ⚠ | <30 hoặc >100 |
| focal_contrast / thumbnail | 0.341 / 0.131 | 0.341 / 0.116 | 0.341 / 0.132 | ≥0.35 / >0.15 |
| Mật độ cạnh vùng chữ / trung bình | 1.0× (nửa trái 1.9×) | — | — | ≤0.3× |
| Số nguồn sáng / focal_light | 1 / 0.81 | 1 / 0.79 | 1 / 0.79 | 1 / ≥0.60 |

Ghi chú: số của tôi khác số hoạ sĩ báo ở accent_vs_family (hoạ sĩ 98°, tôi đo 87° bằng `cinematic_stats`).
