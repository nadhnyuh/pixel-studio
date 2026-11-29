# Công thức vẽ pixel art cho máy vẽ bằng code (recipes)

> Ngày nghiên cứu: 2026-11-29. Dành cho agent vẽ bằng Python+Pillow+numpy trên canvas chỉ số màu (palette-indexed).
> Quy ước: **[F]** = dữ kiện có nguồn (số trong ngoặc = mục Sources). **[S]** = mặc định của nhóm / suy luận từ thực hành, chưa có nguồn trực tiếp. Số [S] là điểm xuất phát an toàn, chỉnh bằng mắt.
> Canvas mặc định: cảnh dọc 180×320 (×6 = 1080×1920), sprite 16/24/32/64 px. Không vẽ nhân vật có bản quyền, chỉ dùng kỹ thuật.

## 0. Luật chung (áp cho mọi công thức)
**Bảng màu & ramp**
- [F] Một ramp tốt: độ sáng tăng đều; bão hoà (S) đỉnh ở giữa, không bao giờ 0% hay 100%; màu tối bão hoà hơn, màu sáng giảm S; tránh vừa S cao vừa B cao (1).
- [F] Hue shift dương: mỗi bước sáng hơn xoay hue ~+20° (tối đa ~20°/bước), sáng ấm dần về vàng, tối lạnh dần về xanh/tím (1). Ramp "thẳng" (chỉ đổi độ sáng) trông đục, khó phối (1)(12).
- [F] Ngoài trời: bóng lạnh (ánh trời), sáng ấm (nắng) (12). Không trộn đen/trắng thuần vào ramp (12).
- [F] Cảnh phong cảnh của Slynyrd chỉ dùng 15 màu (giới hạn 16), tái dùng màu giữa các lớp (11). Vật phẩm/icon ~≤6 màu (9).
- [S] Mặc định: mỗi chất liệu 3–5 sắc (tối nhất, bóng, gốc, sáng, highlight); cả cảnh 16–32 màu. Màu rực chỉ cho điểm nhấn, dùng hiếm (12).
**Ánh sáng**
- [F] Chọn 1 hướng nguồn sáng chính (thường trên-trái hoặc trên-phải) từ đầu và giữ nhất quán (3)(12).
- [F] Không khí mù → bóng mềm, nhạt; không khí trong → bóng sắc, đậm (3).
**Cụm (cluster), nét, nhiễu**
- [F] Không để pixel mồ côi (pixel lẻ một mình) trừ khi rõ ràng thuộc một texture (sao, lấp lánh, highlight mắt) (2)(12).
- [F] Đường cong: bước bậc đơn điệu, vd 1,1,2,3 hoặc 3,2,1,1 hoặc lặp đều 2,1,2; không xen kiểu 1,3,1,2 (12). Thay mặt nghiêng phức tạp bằng bậc ~90° và ~45° (12).
- [F] Không vẽ mọi chiếc lá/ngọn cỏ: gợi texture bằng cụm lặp lại, chừa khoảng trống (2)(7). Biến thể quá nhiều = nhiễu (7).
- [S] Kích thước cụm tối thiểu cho mảng: 2–3 px. Sau khi vẽ, chạy bộ lọc: pixel có 0 láng giềng 4-hướng cùng màu → đổi sang màu đa số quanh nó (trừ lớp "cho phép mồ côi").
**AA, dither, banding**
- [F] AA dùng tiết kiệm; AA quá tay làm nhoè (12). [F] AA bằng tay, không tự động; độ sáng (value) pixel AA ≈ tỉ lệ ô bị nét phủ (phủ ½ → value giữa nét và nền); không lấy trung bình RGB (đục) mà chọn màu cùng value, hue nghiêng về 1 đầu; tái dùng màu sẵn có; đoạn bậc càng dài thì chuỗi AA càng dài, nhiều pixel sắc gần nét hơn; giữ AA bên trong sprite, không AA mép ngoài (nền thay đổi sẽ vỡ); sprite nhỏ AA thành nhiễu; các đoạn song song dài bằng nhau = banding (19). [S] AA chỉ ở đường cong hình ≥24 px, 1–2 màu; sprite ≤16 px gần như không AA.
- [F] Dither dùng ít, và phải làm 2 việc cùng lúc (chuyển màu + texture) (12). [S] Dither chỉ ở ranh giới dải trời, mép bóng, sương; dải chuyển 2–4 hàng, kiểu checker 50% hoặc 25/50/75 theo ma trận Bayer 2×2/4×4; không dither trên nhân vật/icon nhỏ.
- [F] Banding = mép 2 dải màu thẳng hàng song song làm lộ ranh giới; pillow shading = dải đồng tâm bám theo viền (17)(12). Sửa: lệch mép các dải, đặt ranh giới ở đường phân sáng–tối tự nhiên, bẻ gradient thành cụm (12).
**Kiểm tra** [F] xem ở zoom lớn và ở 2× "lùi lại" (12). [S] thêm: xem bản grayscale để kiểm tra tương phản giá trị; xem silhouette 1 màu.

## 1. Bầu trời & mây
**Thứ tự lớp cho cảnh phong cảnh** [F] (11): (1) vạch ngang định đường chân trời → (2) chia trời & đất thành nhiều dải màu (bước quan trọng nhất, chiều sâu đến chủ yếu từ màu) → (3) núi xa → (4) lớp gần → (5) texture cỏ → (6) chi tiết núi + dải sương chân núi → (7) mây cuối cùng; mây xa "nướng" luôn vào gradient trời.
**Trời ngày** [S]: 5–7 dải ngang. Đỉnh xanh đậm, bão hoà nhất; xuống chân trời sáng hơn, nhạt S, hơi ngả cyan/ấm. Dải mỏng dần khi gần chân trời (vd cao 80/60/45/35/25/18 px trên khung 320). Ranh giới: dither 2 hàng hoặc mép răng cưa không đều (đoạn 3–9 px). [F] Gradient có thể pha texture tuyến tính để hoà dải (11).
**Hoàng hôn** [S]: chàm/tím (đỉnh) → hồng tím → cam → vàng nhạt sát chân trời; mặt trời tròn r=8–14 sát chân trời, quầng 2–3 vòng banding có chủ đích (mỗi vòng +3–5 px, màu = trộn màu nắng với trời). Mây hoàng hôn: mặt dưới sáng cam/hồng (nắng chiếu từ dưới), mặt trên tím lạnh.
**Đêm** [S]: không dùng đen thuần; đỉnh xanh-đen (vd #0b1026) → #1d2a5a gần chân trời; vùng chân trời có thể ánh tím/teal từ đèn thành phố.
**Sao** [F] tạo "bảng sao" vài hình & màu khác nhau, lặp và rải có chừng mực, xen màu bổ túc cho chiều sâu (2). [S] cụ thể: 70% sao 1 px màu mờ, 25% 1 px sáng, 5% sao chữ thập 3×3 (tâm sáng, 4 cánh màu mờ); mật độ ~1 sao/80 px² ở nửa trên trời, giảm dần về chân trời; nhấp nháy: mỗi khung đổi độ sáng 10–20% số sao, vòng 4–8 khung. Trăng: đĩa 2–3 sắc + 1 vòng quầng màu trời +1 bậc.
**Mây cumulus** [F] (2)(5): ghép silhouette từ nhiều hình tròn đường kính khác nhau → texture highlight bằng các vòm cung chồng lên nhau → thỉnh thoảng 1 xoắn nhẹ cho cảm giác bồng bềnh. [S] cụ thể: hình tròn r=4–12, đáy phẳng; 3–4 sắc: bóng (pha màu trời, lạnh hơn), gốc, sáng, viền highlight phía nguồn sáng; dải bóng đáy 2–3 px; không viền ngoài; phá đường tròn quá hoàn hảo bằng vài cụm 2–3 px ở mép. Mây xa: nhỏ hơn, dẹt, sát chân trời, tương phản thấp (chỉ 2 sắc). [F] mây gần (lẫn giữa núi) tương phản & chi tiết cao nhất (11).

## 2. Cỏ, đồi, cánh đồng
- [F] Phối cảnh khí quyển: lớp gần bão hoà nhất, tương phản sáng–tối mạnh nhất; mỗi lớp lùi xa giảm S, tăng độ sáng (ban ngày), hue trôi về màu trời; vd trời xanh → cỏ gần ấm, lớp xa ngả xanh dương (11)(5). Càng gần đường chân trời theo chiều dọc càng trông xa (5).
- [F] Texture cỏ = vệt dọc rộng 1 px, ngắn; lớp gần có lá dày, lớp kế cụm cao tối đa 1–2 px, lớp xa bỏ hẳn ngọn cỏ (11). Giữ cụm & tỉ lệ nhất quán (11).
- [F] Lớp cỏ gần thêm 1 sắc tối, tái dùng màu các lớp khác để chuyển mượt (11).
- [S] Đồi: đỉnh là cung ellipse rộng (rx 40–120, ry 10–30), 3–4 sắc, mặt hướng sáng ở trên; mép đỉnh bẻ bằng chỏm cỏ 1–2 px mỗi 3–6 px; đồi sau sáng & xanh hơn đồi trước 1 bậc ramp; 3–4 lớp đồi chồng nhau là đủ.
- [F] Lúa mì/cỏ cao/hoa màu: lặp dày, chồng lớp, tạo thú vị bằng biến thể màu/mẫu (2).
- [S] Hoa rải: chấm 1 px theo nhóm 3–5, 2 màu/loại; mật độ & kích thước giảm theo khoảng cách; luống ruộng là các đường hội tụ về 1 điểm tụ trên chân trời.

## 3. Cây
**Cây lá rộng** [F] (2)(7): tán = nhiều hình tròn cỡ khác nhau → thêm vài pixel ở mép cho viền thô → khối bóng & sáng chung → texture bằng cụm hình lá lặp lại; phác cả cây trước rồi mới tinh chỉnh cụm; lặp cấu trúc cụm tương tự để đồng nhất. Cách module: vài sprite texture nhỏ, nhân bản & xếp lớp thành khối lớn, giữ lớp riêng để làm gió (2).
- [S] Số cụ thể (cây 64 px): 3–6 tròn r=6–14; 4 sắc lá + 3 sắc thân; tỉ lệ ~45% bóng (phía đối nguồn sáng + đáy tán), 35% gốc, 20% sáng; 1 mẫu cụm lá 3×3–5×4 dập lại có xoay/lật; 1–3 lỗ tán thấy trời; thân thon dần, phần ngay dưới tán tối 1 bậc (bóng tán đổ). Cây 16–24 px: bỏ cụm lá, chỉ 3 khối sắc.
**Thông** [S]: 3–6 tầng tam giác chồng, tầng dưới rộng hơn ~20%; mép mỗi tầng răng cưa chĩa xuống 1–2 px; 3 sắc (lõi tối, mặt sáng một phía, viền sáng vài pixel); màu ngả xanh lạnh hơn cây lá rộng; rừng thông xa = silhouette răng cưa 1–2 sắc màu sương.
**Anh đào** [S]: tán như cây lá rộng nhưng 4 sắc hồng: bóng tím hồng (không xám), gốc hồng, sáng hồng-đào, highlight gần trắng ấm; thân nâu-tím tối, vài cành lộ qua khe tán; cánh rơi 1–2 px, 2 khung lật (1 px ↔ 2 px), trôi chéo theo gió; thảm cánh dưới gốc là cụm 1–2 px rải thưa.
**Gió** [F]: tách lớp tán để dịch riêng (2); xem Pixelblog 33 Wind Effects (danh mục nguồn). [S] lắc tán ±1 px vòng 4–8 khung, lớp ngọn lệch pha với lớp dưới.

## 4. Nước
- [F] Phản chiếu: bắt đầu từ bản lật dọc của cảnh rồi thêm highlight; bóng phản chiếu thường hơi ngắn hơn vật gốc (4).
- [S] Cụ thể hồ: lật vùng phía trên bờ, nén chiều cao 0.8–1.0, đẩy màu về màu nước (tối 1 bậc, giảm S, map về màu palette gần nhất); cứ 2–4 hàng dịch ±1 px ngang hoặc chèn 1 hàng màu nước để "gợn"; vệt sáng ngang 1 px cao, dài 2–8 px, gần người xem dài & thưa hơn, xa ngắn & dày; mép bờ 1 px sáng. Animate gợn: dịch các hàng xen kẽ ±1 px theo sin, vòng 8–16 khung. [F] mẫu Slynyrd lặp phản chiếu trong 2 giây (4).
- [F] Sóng: ghép chuỗi hình oval; tròn cho sóng ngắn sâu, oval dẹt cho sóng nông rộng; đỉnh sóng dốc hơn đáy (oval không đối xứng) (4). Mặt nước lấp lánh lặp 6 khung, chuyển động tuyến tính; vùng sáng phản chiếu trùng chỗ sáng của mây (4). Sông: vạch nhịp chảy theo hướng dòng (4).
- [S] Biển: 4–6 dải ngang, sáng hơn & nhạt hơn gần chân trời (phản chiếu trời), đậm hơn gần người xem; vệt nắng/trăng dưới nguồn sáng = cột gạch ngang 1 px ngắn dần lên xa, nhấp nháy bằng đổi chỗ 2–3 khung.
- [F] Thác (3 phần) (4): miệng thác sáng có phản chiếu; dòng chảy = dải dọc võng xuống & tối dần khi rơi rồi vỡ ra ở đáy; bọt nước đáy phải lặp đồng bộ với dòng. [S] dải dọc rộng 1–3 px, 3 sắc + bọt trắng-xanh 2 sắc; animate cuộn dải xuống 1–2 px/khung, vòng 4–6 khung; bọt là cụm tròn đổi hình 3–4 khung.

## 5. Đá & núi
- [F] Đá lớn: viền góc cạnh cho cảm giác cứng; hoặc "khối": đổ mảng màu đặc rồi khoét dần hình; đá nhỏ bỏ viền; hình & màu hợp địa chất (6).
- [S] Đá: 3–4 sắc theo mặt phẳng (mặt trên đón sáng sáng nhất, mặt bên gốc, mặt khuất tối); mép cạnh thẳng 45°/90°; vết nứt = 1 px tối + 1 px sáng ngay dưới/cạnh; rêu là cụm xanh 2 sắc ở mặt trên.
- [F] Núi phân lớp (11): 2 lớp núi gần tối & xanh hơn cỏ gần; 1 lớp xa sáng hơn, xanh hơn, nhạt S, tái dùng màu một dải trời; dải sương ở chân núi; bóng núi xa dùng màu trời.
- [S] Sườn núi chia sáng/tối dọc đường sống núi răng cưa (bước 1–3 px); chóp tuyết 2 sắc (trắng ấm sáng + xanh nhạt bóng); núi xa nhất chỉ 1–2 sắc, gần như silhouette.

## 6. Nhà, mái, cửa sổ sáng ấm
- [F] Gạch: nhóm khối đặc thành mẫu gạch, chừa trống nhiều chỗ, không tô viền từng viên; muốn thô thì cho vài viên lồi/lõm có sáng/bóng (2).
- [S] Phối cảnh: chọn 1 (mặt chính diện hoặc 3/4 với cạnh chéo 2:1) và giữ cho cả cảnh. Mái: 3 sắc + 1 viền highlight ở mép mái phía sáng; hàng ngói = vạch ngang mỗi 2–3 px, có ngắt lệch; mái hiên đổ bóng 1–2 px lên tường. Tường 2–3 sắc; chân tường tối 1 bậc (AO).
- [S] Cửa sổ ấm (đêm/hoàng hôn): lòng kính vàng-cam (2 sắc: trên sáng hơn), khung tối màu gỗ, song chữ thập 1 px; quầng: 1 vòng 1 px màu trộn (vàng + màu tường) quanh khung; vệt sáng đổ xuống đất = hình thang 1 bậc sáng ấm, dài 1.5–2× chiều cao cửa. Ban đêm cửa sổ + đèn là vật sáng nhất cảnh; phần còn lại giảm S, ngả xanh-tím.
- [S] Khói ống khói: 3–5 cụm tròn nhỏ dần, trôi chéo, 2 sắc, vòng 6–8 khung.

## 7. Nội thất ấm cúng & đèn bàn
- [F] Xem Slynyrd 35 (Top Down Interiors), 54 (isometric, khung cảnh gia đình ấm) cho bố cục (danh mục nguồn).
- [S] Phòng: góc nhìn chính diện hoặc 3/4; tường sau 2 sắc + 1 dải chân tường; sàn ván = vạch song song mỗi 4–6 px, mối nối lệch. Đồ vật xếp theo 3 tầng chiều sâu; sách: gáy cao 6–10 px chênh nhau, 3–4 màu palette, xen 1 cuốn nghiêng.
- [S] Đèn bàn: bóng đèn 2–3 px gần trắng ấm; chụp đèn 3 sắc, mép dưới sáng; nón sáng = tam giác/hình thang, KHÔNG phủ trắng alpha mà map mỗi bề mặt bên trong sang sắc sáng hơn 1–2 bậc trong ramp của chính nó (ngả ấm); vũng sáng trên bàn = ellipse dẹt, 2 bậc giảm dần; ngoài nón: phòng tối, lạnh (xanh tím), suy giảm 2–3 bậc theo khoảng cách. Thêm vật nhỏ phát sáng thứ 2 (cửa sổ trăng, màn hình) màu lạnh để tương phản ấm/lạnh.

## 8. Ánh sáng & glow vẽ tay
- [S] Glow (đèn lồng, nến, đom đóm): lõi 1–3 px gần trắng ấm → vòng 1: vàng-cam sáng (dày 1–2 px) → vòng 2: màu nền +2 bậc ấm (dày 2–4 px) → vòng 3: màu nền +1 bậc, mép ngoài dither checker. Mỗi vòng là màu palette cố định (trộn màu đèn với màu nền rồi map về palette), không dùng alpha. Tổng bán kính 4–8× lõi. Vật trong quầng: mặt hướng đèn có viền sáng 1 px (rim light) màu đèn.
- [S] Nhấp nháy: đổi bán kính vòng 2–3 ±1 px ngẫu nhiên có giới hạn, vòng 4–6 khung.
- [S] God rays: 3–6 dải chéo song song (cùng góc, vd 1:2 hoặc 1:3), rộng 3–10 px không đều, khoảng cách không đều; màu = nền +1 bậc sáng ấm (chỉ 1 bậc!); mờ dần về cuối bằng dither 75→50→25%. Chỉ trên nền tối-trung bình.
- [S] Bloom thủ công: nơi pixel sáng nhất chạm nền tối, chèn 1 px màu trung gian quanh vùng sáng; highlight mạnh nhất chỉ ở 1–3 điểm/cảnh. [F] Highlight quá nhiều làm nhiễu & đổi nhận diện màu vật (12).
- [F] Vật sáng (mặt trời, plasma) dùng viền màu thay vì viền tối (12).

## 9. Thời tiết
**Mưa**: [F] vệt 1 px xám nhạt/xanh mờ, độ dốc cố định (vd 2:1); nghiêng càng nhiều = gió càng mạnh, nghiêng quá trông như trượt ngang (14). [F] 3 khung là đủ vì hạt rơi nhanh (15); quy trình pixel 4 khung, mỗi khung dịch vệt 4–6 px xuống (14); tile mưa LPC lặp 10 khung (16). [F] Chiều sâu: lớp xa mảnh, nhỏ, mờ, chậm hơn (15)(16). [F] Mẫu 4 khung (14): 10–15 vệt rải ngẫu nhiên, ra đáy thì quay lên đỉnh với x lệch nhẹ; té nước khung 1 = vạch ngang 2 px, khung 2 = vòng rỗng rộng 4 px cao 1 px, khung 3 = tách 2 chấm 1 px bay ra, khung 4 = xoá; vũng nước chứa bản tối, nhạt của đèn phía trên; phản chiếu: khung 2 và 4 dịch các hàng ±1 px, khung 1 và 3 trả về. [S] Vệt dài 3–6 px (gần) / 2–3 px (xa); 2–3 lớp; cả cảnh giảm S 1 bậc, tối 1 bậc; vũng nước phản chiếu đèn.
**Tuyết** [S]: hạt 1 px (xa) và 2×2 hoặc dấu cộng (gần), trắng ấm + 1 sắc bóng xanh nhạt; rơi 1 px/khung (gần), 1 px/2 khung (xa); lắc ngang ±1 px theo sin chu kỳ 8–12 khung [F: trôi qua lại nhẹ (khác mưa)] (15); tuyết đọng: mũ dày 2–3 px trên mép trên mọi vật, sáng ở trên, bóng xanh ở mép dưới, mép mũ gợn 1 px.
**Sương mù** [S]: hoà màu vật về màu sương theo độ sâu (25/50/75%) rồi map về palette; giữa các lớp chiều sâu chèn dải sương ngang có mép dither; sương che chân vật (dải ở đáy núi/cây) [F: dải sương chân núi] (11); giảm tương phản lớp xa còn 1–2 sắc.

## 10. Nhân vật chibi & thú nhỏ (16/24/32 px)
- [F] Ở cỡ nhỏ đầu chiếm 1/3–1/2 chiều cao sprite; tỉ lệ thật ở cỡ nhỏ ra que, mất cá tính (8). Giữ sprite trong khung; nhân vật 23 px trong ô 24 chừa 1 px cho nhún khi đi (12).
- [S] Tỉ lệ cụ thể: 16 px → đầu 7–8, thân+chân 8; mắt 1×1 hoặc 1×2, cách nhau 2–3 px, không miệng hoặc 1 px. 24 px → đầu 10–12; mắt 1×2/2×2, 1 px highlight. 32 px → đầu 14–16, thân 8–10, chân 4–6; mắt 2×3 có 1 px highlight trên-ngoài, miệng 1–2 px, má hồng 1–2 px. Mắt đặt ở nửa dưới đầu → trông dễ thương.
- [S] Màu: mỗi chất liệu 3 sắc + highlight hiếm; da hue-shift (bóng tím-ấm → cam → vàng nhạt) [F] (12). Viền 1 px màu tối của chính vật (không đen thuần), viền phía sáng nhạt hơn 1 bậc [F: dùng mix đường tối/ẩn/sáng, viền trên nhạt] (12); [F] bỏ viền đáy chỗ tiếp đất để vật không lơ lửng (12). Thêm bóng đổ ellipse 1–2 px dưới chân.
- [F] Quy trình động: làm "dummy" các bộ phận màu phẳng trước, chưa chi tiết đến khi chuyển động ổn (8); animate từng bộ phận qua mọi khung (chân → tay → đầu → thân) (10); hông và vai lên xuống ngược pha, cùng biên độ (10).
- [F] Đi bộ 4 khung, chạy 8 khung (đi mượn khung chạy, bỏ khung sải rộng, phát chậm hơn); vẽ 3 hướng (lên, xuống, ngang) rồi lật ngang (8).
- [F] Đi bộ chi tiết 8 khung (rút gọn được còn 6 hoặc 4): Contact (gót chạm, tay chân ở cực biên, người THẤP nhất) → Down → Pass (chân bắt chéo giữa, người CAO nhất) → Swing; khung 5–8 lặp đối xứng 1–4. Đường đi của đầu là sóng tam giác, không phải sin đều (20).
- [S] Idle 2–4 khung: thân/đầu nhún 1 px ở khung 2–3, 300–500 ms/khung. Chớp mắt: 1 khung mắt nhắm (vạch 1 px ngang) 80–150 ms, mỗi 2–4 s, ngẫu nhiên nhẹ. Đi: 100–150 ms/khung; khung "passing" thân cao hơn 1 px.
- [F] Thú 4 chân: chân sau đi trễ 1 bước so với chân trước khác bên; quãng đường chân trước = chân sau, kẻo thân co giãn như đàn accordion; animate từng cặp chân, rồi thân, đầu, đuôi (10). Chim vỗ cánh: mẫu dùng 8 khung, ít hơn vẫn được; khung cực biên là keyframe (10).
- [S] Thú nhỏ (mèo/cáo 16–24 px): đầu ≥40%, tai tam giác 2–3 px, đuôi là "chữ ký" silhouette; vẫy đuôi 2 khung; ngồi idle thở bằng đổi 1 hàng pixel ngực.

## 11. Icon đồ ăn / vật phẩm
- [F] 16×16 khớp lưới ô; ≤~6 màu/vật; phép chiếu (ngang/top-down) nhất quán cả bộ; cùng "vũ trụ" phong cách (9). Idle đơn giản: lấp lánh hợp tiền, kỳ với đồ ăn; nảy cho vật trên đất, nhấp nhô cho vật bay; xoay quá phức tạp trừ vật đơn giản nhất; 1 hệ thống thống nhất (9).
- [S] Công thức 16/32 px: silhouette trước (phải đoán được vật chỉ bằng 1 màu); đồ ăn nhìn 3/4 từ trên chéo xuống; nguồn sáng trên-trái; 3 sắc chính + 1 highlight 1–2 px (bóng loáng: highlight gọn, gần trắng ấm) [F: ramp ngắn cho bề mặt bóng, ramp dài chỉ cho kim loại] (12); viền màu tối; bóng đáy ellipse 1–2 px. Đồ ăn: màu ấm bão hoà vừa, thêm chi tiết "ngon" (hơi nước 2–3 vệt cong mờ, lớp sốt bóng 1 px, vụn 1 px theo cụm).

## 12. Bố cục chừa chỗ cho chữ (180×320)
- [F] Vùng an toàn 1080×1920 (bảo thủ): trên ~120 px, dưới 320–660 px, hai bên 60–120 px (xem docs/research/viral-formats.md) (18). Quy đổi ×1/6 cho 180×320: trên ~20 px, dưới 53–110 px, hai bên 10–20 px (cạnh phải rộng hơn vì cột nút).
- [S] Dành 1 vùng "yên" cao 60–90 px (trời, tường, mặt nước) ở 1/3 trên cho chữ: ít chi tiết, tương phản thấp, không dither, không sao dày. Chủ thể ở 1/3 giữa–dưới, trên mép an toàn dưới. Chữ pixel: màu sáng nhất/tối nhất palette, viền hoặc bóng 1 px màu tương phản; không đặt chữ đè vùng texture.
- [S] Dẫn mắt: đường chân trời ở 55–70% chiều cao (trời rộng cho chữ) hoặc ở 30% (cảnh cận, chữ trên nền đất phẳng); 1 điểm sáng/điểm nhấn chính, đặt gần giao điểm 1/3.

## 13. Chuyên nghiệp vs nghiệp dư — 10 lỗi hay gặp & cách sửa
1. **Pillow shading** (tối ở mép, sáng dần vào tâm) → chọn nguồn sáng, tô bóng theo khối, kết thúc gradient đột ngột tại đường phân sáng (12)(17).
2. **Banding** (mép các dải thẳng hàng) → lệch mép, đặt ranh giới ở đường phân sáng tự nhiên, bẻ thành cụm (12).
3. **Pixel mồ côi / nhiễu** → gom chi tiết thành cụm; dọn pixel lẻ ở mảng lớn (cỏ, nước); làm tile "yên" và "bận" rồi trộn (12)(2).
4. **Jaggies** (nét răng cưa không đều) → bước bậc đơn điệu 1,1,2,3; dọn sau khi sửa góc (12).
5. **AA & dither quá tay** → AA chỉ ở đường cong lớn; dither chỉ khi vừa chuyển màu vừa tạo texture (12).
6. **Đen/trắng thuần, viền đen khắp nơi** → bóng hue-shift tối, viền màu tối của vật, viền phía sáng nhạt hơn (12).
7. **Ramp thẳng, quá bão hoà, màu "sách tô" (cỏ xanh lá, nước xanh dương)** → hue shift ~+20°/bước, màu rực chỉ cho điểm nhấn (1)(12).
8. **Nguồn sáng lẫn lộn** → 1 hướng chính cho cả cảnh; nguồn phụ yếu hơn rõ rệt (3).
9. **Chi tiết quá mức / quá nhiều màu** → ít màu hơn thường đẹp hơn; gợi thay vì vẽ từng lá (12)(2)(7).
10. **Vật lơ lửng, phối cảnh/khối không nhất quán, pixel lệch cỡ** → bỏ viền đáy + bóng tiếp đất; 1 phép chiếu cho cả bộ (9)(12); [S] chỉ scale nguyên lần (×6 nearest), không xoay/scale lẻ làm pixel méo.
Bonus [F] (11): chiều sâu đến chủ yếu từ màu — sai phối cảnh khí quyển là lý do số 1 cảnh trông "phẳng".

## 14. Ghi chú cho người viết code [S]
- Mọi "trộn màu" (glow, sương, phản chiếu) = tính màu trộn trong RGB/OKLab rồi **map về chỉ số palette gần nhất**; không để màu ngoài palette lọt vào canvas.
- Hình tròn/ellipse: rasterize midpoint rồi kiểm bước bậc; hình tròn r≤3 vẽ tay bằng bảng tra (r=2: hàng 2-4-4-2…).
- Hạt (sao, mưa, tuyết, cánh hoa) seed cố định để vòng lặp liền; chuyển động vòng: dịch theo modulo chiều cao vùng.

Sources:
1. https://www.slynyrd.com/blog/2018/1/10/pixelblog-1-color-palettes
2. https://www.slynyrd.com/blog/2018/2/15/pixelblog-2-texture
3. https://www.slynyrd.com/blog/2018/6/15/pixelblog-6-light-and-shadow
4. https://www.slynyrd.com/blog/2018/10/12/pixelblog-10-water-in-motion
5. https://www.slynyrd.com/blog/2018/11/16/pixelblog-11-landscape-pixeling
6. https://www.slynyrd.com/blog/2019/1/22/pixelblog-13-rocks
7. https://www.slynyrd.com/blog/2019/3/7/pixelblog-15-plant-life
8. https://www.slynyrd.com/blog/2019/10/21/pixelblog-22-top-down-character-sprites
9. https://www.slynyrd.com/blog/2019/12/21/pixelblog-24-items
10. https://www.slynyrd.com/blog/2020/1/23/pixelblog-25-motion-cycles
11. https://www.slynyrd.com/blog/2026/5/27/pixelblog-62-landscape-backgrounds
12. https://www.androidarts.com/pixtut/pixelart.htm (Arne Niklas Jansson, "Pixel art tutorial")
13. https://gumroad.com/l/pixel-logic (Pixel Logic, Michael Azzi — chỉ xác minh được mục lục: line art, AA, readability, dithering)
14. https://budgetpixel.com/blog/how-to-animate-pixel-art-rain-and-reflections-in-4-frames
15. https://tips.clip-studio.com/en-us/articles/7699
16. https://opengameart.org/content/lpc-rain-animation
17. https://repository.tudelft.nl/file/File_65d43acd-9779-4eab-999b-9bcd4f0a96a9 (định nghĩa banding/pillow shading)
18. /home/user/pixel-studio/docs/research/viral-formats.md (nghiên cứu nội bộ về safe zone)
19. https://pixelparmesan.com/anti-aliasing-fundamentals-for-pixel-artists
20. https://www.slynyrd.com/blog/2024/5/24/pixelblog-50-human-walk-cycle
- Danh mục Slynyrd (cây top-down 44, gió 33, nội thất 35, isometric 54, phố 14, mặt anime 29, đi bộ 50): https://www.slynyrd.com/pixelblog-catalogue
- Danh mục tutorial Lospec: https://lospec.com/pixel-art-tutorials
- AdamCYounis, thiết kế palette trong Aseprite (tóm tắt thứ cấp): https://stevelilleyschool.blogspot.com/2021/02/designing-pixel-art-color-palettes-in.html
- Chưa đọc được: blog Saint11/Pedro Medeiros (blog.studiominiboss.com bị chặn mạng), Medium "Pixel Grimoire" (403); Brandon James Greer, MortMort chủ yếu là video, chưa trích được.
