# Lỗi đã gặp (từ phê bình + mắt người dùng) — tự soát từng dòng trước khi giao

Mỗi khi người dùng/phê bình chỉ ra lỗi mới: thêm 1 dòng vào đây (ngắn, kèm cách sửa).

## Từ mắt người dùng 3 cảnh đầu (2026-11-30, đã đối chiếu ảnh thật)
- **cloud-sea — mặt trời xấu**: đĩa sáng + quầng đồng tâm, thiếu lớp màu, mây gần không có rim light ấm → lõi trắng-vàng / vành cam / quầng tím (≥3 lớp màu), viền sáng ấm 1px lên đỉnh mây gần hướng mặt trời, tia loang không đều.
- **snow-lamp — người không hài hòa**: người ~22px vs đèn ~110px (≈1:5, quá nhỏ), đứng trơ giữa tuyết, không bóng, không liên hệ ánh đèn → tỉ lệ người ≈1/3 cột đèn, bóng đổ dài ngược hướng đèn, viền sáng phía đèn, đứng gần/trong vũng sáng.
- **snow-lamp — nhành cây chết**: cành đều, song song, nét mảnh không giảm dần → thân dày 3–4px thu dần còn 1px, cành rẽ góc lệch, tuyết đọng lệch trên mặt trên cành, không đều khoảng.
- **Cả 3 — thiếu chiều sâu**: màu đẹp nhưng lớp tiền/trung/hậu cùng độ sáng-bão hòa (rõ nhất snow-lamp: hậu cảnh gần như cùng xanh navy với trung cảnh) → hậu cảnh nhạt hơn + lạnh hơn + ít bão hòa, trung cảnh trung gian, tiền cảnh tối nhất/bão hòa nhất; luôn có vật khung tiền cảnh (cành, đá, lan can).

- **Cả khung một tông màu** thua trong so cặp của người dùng (8 cặp, hướng chưa chắc) → luôn có ≥2 họ màu lạnh-ấm quanh tâm điểm, trời có vật thể (mặt trời/mây khối/sao), tâm điểm rõ (người + nguồn sáng).

## Ánh sáng
- Vũng sáng như **bia bắn/miếng dán**: elip đồng tâm đều + viền checker → méo bán kính ±2px bằng nhiễu, mép Bayer4, lõi vũng tối hơn kính đèn, vòng ngoài pha màu lạnh của nền (không be/xám bùn).
- Quầng đèn là **đĩa phẳng** → nhiều bậc mềm, không lộ mép.
- Ngược lại: quầng **5 bậc đặc lồng nhau** = bản đồ đường đồng mức/cục bông, và **đèn chỉ là ô sáng trên cột, không có chụp/khung** → vẽ thân đèn 1px tối che cắt quầng, quầng ≤3 bậc, lệch tâm về phía mặt phản chiếu (pier-lantern v3).
- Mặt trời có **viền vòng cam** = trông như đồng xu → bỏ viền, quầng đặc tối dần ra ngoài.
- Vật khác **sáng át nguồn nhấn** (đỉnh núi, tường) → hạ 2 bậc, chỉ giữ viền sáng 1px phía nguồn.
- Hạt ấm (tuyết/mưa) **ngoài vùng sáng** trông như tàn lửa → chỉ tô ấm trong nón sáng.
- Vật không đổ bóng (ghế dưới đèn) → thêm bóng.

## Hình khối & tay nghề
- Mây vẽ bằng **nét viền 1px** → khối có 3 sắc; viền sáng chỉ ở đỉnh hướng nguồn sáng; mây gần che viền mây xa; xoá gạch lơ lửng.
- **Dải thẳng như kẻ thước** (trời, ranh đất) → răng cưa/dither/gợn.
- Halo nhiều dải: **dải ngoài một màu lạnh đặc, bán kính >2× lõi** → đọc là đám mây/miếng dán; dải ngoài mỏng, dither trộn nền, lõi đủ lớn (pier-lantern v2).
- Mây ti/hạt **lặp đều như mã Morse** → cụm ngẫu nhiên có seed.
- Bóng là **khối chữ nhật cạnh đứng** → theo hướng mặt phẳng; sương không cắt mất silhouette.
- Cây xa/gần **nhiễu, pixel mồ côi** → cụm liền, mũ tuyết thành đoạn liền.
- Phản chiếu như **bậc thang / viên gạch** → vệt dọc mềm, đứt quãng tự nhiên.
- Bóng **cọc lan can/cầu tàu trên nước lặp đều như hàng rào** + sheen kéo thành dải xám suốt khung → sheen chỉ trong nón dưới đèn, bóng cọc đứt quãng, dài lệch 2–5px (pier-lantern v2).
- **Xe máy trông nghiêng/đổ** (người dùng bắt): đầu xe chéo, thân là khối đen, không thấy bánh chạm đất → vẽ thẳng đứng nhìn ngang, 2 bánh chạm đất, yên/thân rõ; chân chống nghiêng ≤3°. Kiểm vật nhân tạo (xe, ghế, cột) có **đứng thẳng và chạm đất** không.

## Bố cục & câu chuyện
- Nhân vật **xám trung tính, ngồi ngoài nón đèn** (cách cột 40px) → thumbnail đọc là cọc/đá dù code có rim; đặt trong nón ≤12px từ cột, viền ấm ≥6px phía đèn, 1 khối màu ấm (khăn) ≥2×3px (pier-lantern v3).
- Người/ghế/đèn **xếp hàng ngang**, không liên kết → dấu chân/đường dẫn nối nhân vật với ánh sáng; viền sáng 1px phía đèn.
- Tiền cảnh **trống** → gò/vật thể có texture; chi tiết dồn về tâm điểm (mật độ cạnh tâm ≥1.5× trung bình).
- **Không chừa chỗ chữ** hoặc chữ đè vùng rối/sáng → chừa dải tối phẳng trước khi vẽ.
- Bản 9:16: nhân vật lọt vào vùng caption TikTok / đáy chết → nâng nhân vật, có neo tối ở đáy.
- Chuyển động quá ít (<2% px) → thêm hạt sáng hơn/nhiều hơn.
- Nhân vật **ghép từ hộp chữ nhật** (đầu vuông rộng bằng vai, không cổ/chân) → đọc là hộp thư/robot dù đúng chỗ, có rim; đầu tròn hẹp hơn vai, khe cổ 1px, vai xuôi, chân/tay tách khối (pier-lantern v4).
- Motion đo trên frames 12 fps PASS nhưng MP4 24 fps giữ mỗi frame 2 lần → `review(path)` ra motion/2 (2.64%→1.33%) → chỉ báo số đo trên file final (pier-lantern v4).
- Thay người bằng `parts.figure` nhưng giữ màu cũ (áo mat_3/mat_4 xám, khăn bị che) → đúng dáng vẫn đọc tượng đá; đổi `colors` cùng lúc: áo 1 họ màu có hue, khăn acc ≥2×3px phía đèn (pier-lantern v5).
- Vòng sửa chỉ làm 1/3 lỗi nặng của phê bình trước → điểm đứng yên; mỗi vòng sửa đủ 3 lỗi nặng, ghi đã sửa lỗi nào trong notes (pier-lantern v5).
- Hộp `figures=` cho review gồm cả cần câu/đồ cầm tay → figure_readable đo cả nền (fill/head sai); hộp chỉ ôm thân người (pier-lantern v5).
- Đẩy motion qua 2% bằng hạt 1px (đom đóm 34, glint) → orphans 2.08% FAIL trên MP4; motion bằng vật có khối (thuyền lắc, sương, gợn ≥3px); và values/tâm điểm phẳng không sửa được bằng vòng chi tiết — đặt cỡ tâm điểm (≥1/6 cao) + dải giá trị ngay trong brief (pier-lantern v6).
