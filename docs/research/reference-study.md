# Học từ 6 clip tham khảo (lyric edit pixel art): mục tiêu phong cách đo được

Ngày 2026-11-30. Nguồn: 6 clip TikTok người dùng gửi (của nghệ sĩ khác; **không lưu trong repo**). Chỉ học nguyên lý.
Không sao chép, không đồ lại; mọi bảng màu dưới đây là công thức **tổng quát hoá** từ nhiều cảnh, không phải màu của một tác phẩm.
Nhãn: **[M]** đo bằng numpy/ffmpeg · **[V]** quan sát bằng mắt · **[S]** đề xuất của chúng ta, cần thử.
Cách đo: tách cảnh (khác biệt histogram + độ sáng), lấy khung giữa cảnh, tìm lưới pixel (FFT profile cạnh), lấy mẫu ở tâm ô,
gom màu trong OKLab (ΔE < 0.04, chỉ đếm cụm ≥ 0.2% diện tích), che watermark TikTok. Có H.264 nên số màu hơi bị thổi lên.
Đơn vị sáng là OKLab L (0..1). Mốc quy đổi: L 0.25 ≈ xám sRGB #222222, L 0.13 ≈ #070707.

## 0. Năm mục tiêu quan trọng nhất
1. **Tông tối**: ở cảnh đêm, ≥ 60% pixel có L < 0.25 (tham khảo: trung vị 68%). p99 chỉ 0.65–0.80. Ánh sáng là thứ hiếm. [M]
2. **Một ánh sáng nhấn**: màu nhấn chiếm **0.2–1%** diện tích, chroma ≈ 0.16 (gấp khoảng 3 lần nền), L cao hơn nền khoảng 0.4. Màu nhấn thường ấm (h 20–70°) trên nền lạnh (h 240–275°). [M]
3. **Một họ màu chủ đạo**: ≥ 80% chroma nằm trong một cung 90° (trung vị 0.82, ở cảnh đêm 0.86). Màu nhấn hoặc là màu tương đồng (< 30°), hoặc gần bù (> 100°), hiếm khi ở giữa. [M]
4. **Độ phân giải 320x180, 24–40 màu mỗi cảnh** (trung vị đo được ≈ 330x186 và 31 màu). Cảnh ngày nhiều màu hơn cảnh đêm (40 so với 24). [M]
5. **Camera đứng yên, chuyển động cục bộ**: ở hơn một nửa số cảnh, < 6% pixel chuyển động. Nhịp hình ~10 fps. Cắt cảnh cứng mỗi ~2 s, đúng 1 ô nhịp nhạc. Chữ serif trắng nằm giữa khung. [M]

## 1. Định dạng và nhịp cắt [M]
- 6 clip dài 17–32 s, 30 fps. Khung 1024x576 (16:9) ở 3 clip, 922x576 (16:10) ở 2 clip, 768x576 (4:3) ở 1 clip. Đuôi clip là end card TikTok ~2 s, không tính.
- **54 cảnh**, mỗi clip 8–11 cảnh (không phải ~4 như ước lượng ban đầu). Mỗi cảnh dài trung vị **2.0 s** (IQR 1.8–2.3). Clip nhạc chậm dài 3.1–3.5 s mỗi cảnh.
- Tempo ước lượng bằng onset/autocorr (sai số quãng tám là có thể): mỗi cảnh ≈ **1 ô nhịp (3–6 phách)**, và các cảnh trong cùng clip đều nhau.
- 49/54 chuyển cảnh là **cắt cứng**. Fade từ/đến đen chỉ có ở cảnh đầu và cuối. Có 1 lần chuyển bằng vệt glitch ngang (RGB smear).
- Mỗi clip pha nhiều kiểu cảnh: thiên nhiên, phố, nội thất, nhân vật. Hai cảnh liền nhau luôn đổi tông sáng/màu, nên nhịp vẫn rõ khi tắt tiếng.

## 2. Bảng mục tiêu đo được (trung vị, IQR trong ngoặc)
| Chỉ số | Tham khảo, tất cả (54) | Đêm (30) | Ngày (10) | Mục tiêu của ta [S] |
|---|---|---|---|---|
| Lưới pixel (ở 1024 ngang) | 3.1 px → ~330x186 (292–396) | | | **320x180**, x6 |
| Lưới sạch (x = y, đỉnh rõ) | 42/54; 12 cảnh lưới lệch hoặc mờ (bị resample/filter) | | | luôn sạch, nearest |
| Số màu (cụm ≥ 0.2%) | 31 (22–49) | 24 | 40 | đêm 20–30, ngày 32–48 |
| % pixel L < 0.25 | 47% (22–68) | **68%** | 5% | đêm ≥ 60%, ngày 3–10% |
| % pixel L < 0.40 | 80% (51–92) | 91% | 16% | đêm ≥ 85% |
| % pixel L > 0.75 | 1.8% (0.4–8.6) | 0.9% | 23% | đêm ≤ 1% (chỉ lõi đèn, trăng, sao) |
| L p05 / trung vị / p99 | 0.11 / 0.27 / 0.78 | 0.09 / 0.19 / 0.74 | 0.31 / 0.62 / 0.94 | floor ≥ 0.10 (an toàn H.264) |
| Chroma TB / ở vùng tối (L < .35) / ở vùng sáng | 0.068 / 0.047 / 0.083 | 0.054 / 0.043 | 0.087 | bóng **có màu**, C ≈ 0.04–0.06 |
| % pixel C > 0.12 | 10% (2–21) | | | ≤ 15% |
| Màu nhấn: diện tích / C / L | 0.4% (0.2–0.9) / 0.16 / 0.68 | | | 0.2–1% / 0.14–0.20 / 0.6–0.9 |
| L nhấn − L nền | +0.42 (0.25–0.49) | | | ≥ +0.35 |
| Họ màu chủ đạo (cung 90°) | 0.82 (0.66–0.91) | 0.86 | | ≥ 0.80 |
- Histogram L trung bình dồn ở L 0.10–0.25 (40% pixel), rồi trải mỏng tới 0.9. Đây là **"đáy dày, đỉnh mỏng"**, không phải chuông ở giữa.
- Hue chủ đạo: 24/54 cảnh xanh dương–chàm (h 240–300°), 15 cảnh ấm đỏ/cam/nâu, 8 cảnh xanh lá, 7 cảnh teal–cyan. Màu nhấn: 35/54 là đỏ–cam–vàng (h 20–110°). Trong 31 cảnh nền lạnh, 19 cảnh có màu nhấn ấm.
- Điểm nhìn (tâm vùng tương phản + chroma cao nhất, bỏ dải chữ): 32/54 ở hàng giữa, 19 ở hàng dưới, chỉ 3 ở hàng trên. **1/3 trên của khung là vùng yên** (trời). [M]
- Viền tối: pixel L < 0.2 chiếm 38% ở 20% đáy khung và 36% ở hai mép, nhưng chỉ 24% ở vùng giữa. Tiền cảnh tối đóng khung, phần giữa sáng hơn. [M]

## 3. Luật ánh sáng và màu rút ra [V+M]
- **Ba lớp sáng**: nền (ambient, chiếm 80–95% diện tích, C 0.03–0.07) → nguồn sáng chính (cửa sổ, đèn, trăng, mặt trời) → màu nhấn (≤ 1%), nằm ngay tại nguồn sáng và nơi nó dội lên bề mặt gần.
- **Màu nhấn chỉ nằm ở chỗ sáng nhất.** Vùng xa nguồn sáng không có điểm bão hoà nào. Riêng cảnh "đỏ noir" dùng đỏ làm nhấn trên nền gần đen trung tính.
- **Vùng nhận sáng đổi sang hue của đèn.** Nhà đêm có cửa sổ cam thì tường gần cửa sổ ngả cam, mái xa giữ chàm. Không dùng đĩa glow tròn.
- **Trời làm bằng mảng phẳng hoặc dải ngang cứng** (cảnh hoàng hôn núi: bậc 2–4 px xen sọc 1 px). Hầu như không thấy checker dither diện rộng. Vừa đúng chất pixel vừa chịu nén video tốt.
- **Chiều sâu 4–6 lớp**, mỗi lớp xa hơn thì sáng hơn và nhạt hơn (đêm: sương chàm; hoàng hôn: tím → hồng). Lớp gần nhất gần như đen (L 0.08–0.15) và có viền sáng ở cạnh hướng về nguồn sáng.
- **Tương phản dồn vào điểm nhìn**: mép khung và tiền cảnh có tương phản thấp, vùng chữ ở giữa thì tối và ít chi tiết.

## 4. Chín công thức bảng màu tâm trạng (OKLCh L/C/h → hex) [M→S]
Mỗi công thức gồm ramp nền (tối → sáng) và ramp nhấn. Diện tích nhấn ghi bên cạnh. Bậc tối nhất giữ L ≥ 0.10. Ramp lệch hue theo L (tối ngả tím/xanh, sáng ngả vàng).
1. **Chàm đêm + cửa sổ ấm** (nhà và phố đêm). Nền h 272→258: L .10/.15/.20/.26/.34/.45, C .03–.07 → `#02030c #06091e #0e132f #192241 #28365a #405677`. Nhấn (≤ 1%): L .55/.72/.90, h 45→88 → `#ae5528 #e68c2c #fadb90`.
2. **Đêm tuyết xanh + đèn đường**. Nền xanh đậm hơn công thức 1, tuyết là màu xanh chứ không trắng: L .12–.70, C .05–.10, h 262→240 → `#000418 #001339 #062b5f #244f7c #50799b #83a3bb`. Nhấn và quầng: `#b47825 #e5bf6d #f7efd1`.
3. **Trời sao lam** (trời đêm bão hoà, sao). Nền h 264, C tăng theo L, tới .21 → `#030309 #010418 #010f51 #022187 #013abd`. Sao và nhấn: `#4cd1ee #e6f4fe`, < 0.5%.
4. **Đỏ noir** (gần đen trung tính + một đỏ). Nền C ≤ .04, h 300→5: `#040305 #08060c #110a13 #28171f #442a30`. Nhấn h 25–35: `#79191b #c2181d #ef5b36`, 1–3%. Cảnh tối nhất: 82% pixel có L < .25.
5. **Hoàng hôn núi và biển mây**. Bóng tím–chàm: `#0c0b1a #1b1c36 #2b3259 #474980 #7b63a3`. Ánh sáng đào → vàng: `#dd7767 #f5a06f #fcd08b #fcf2cd`. Màu ấm chỉ có ở mép mây và sườn núi quay về mặt trời.
6. **Đèn bàn hổ phách** (nội thất). Nền "đen ấm" h 80→62: `#040301 #0b0703 #1b1207 #302011 #4c3521`, cộng 1 màu lạnh đối trọng `#355f6a` (cửa sổ). Đèn: `#ad5622 #db8833 #f2c275 #f9ebbe`.
7. **Rừng ngọc lục đêm** (đom đóm, hồ sen). Nền teal → lục: `#000406 #000c0e #001b1b #032d29 #144738 #2e663c`. Nhấn: `#419547 #b7df6b #efe9c3`, đom đóm < 0.3%.
8. **Ngày pastel** (trời lớn, mây kem). Trời teal–lam: `#103243 #00656a #1b8fa5 #5db2cc #a6d3df #f3efdc`. Cỏ: `#337344 #60a750 #a2ce72`. Nhấn vàng `#f2cf3b`. Phải có ~5% pixel ở L ≤ .30 làm neo tối.
9. **Mưa teal–cam** (phố mưa, chạng vạng). Nền h 250→215: `#010408 #05101c #0d2436 #1c4351 #376c79 #5a909d`. Đèn natri: `#d55c13 #f5a33a`. Neon đỏ tuỳ chọn `#c92f33`.
- Một cảnh dùng **1 công thức + tối đa 1 ramp vật liệu phụ** (gỗ, da, lá). Cả clip nên luân phiên giữa nóng và lạnh.

## 5. Mẫu bố cục 16:9 (thumbnail 30x7 ≈ 320x180)
Ký hiệu: `.` trời · `*` sao · `o` nguồn sáng/nhấn · `#` bóng tối/silhouette · `~` mây hoặc nước · `T` dải chữ · `f` người nhỏ · `=` mặt đất.
```
  .   *   .    .  *    o   .      .   *    .   ____/\_______   
 *  .    .   *    .   .    *        .    .   _/  o    o     \_ 
   .  TTTTTTTTTTTTTTTTTT  .       *  .      |  o  ____  o    | 
 .   *    .     .   *    .  *       .   .   |  o  |##|    o  | 
   *   .    *     .    *   .     ##   .  ###|_____|##|_______| 
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~   ###########=====####========= 
####################f#########   ############################# 
```
- **T1 Trời lớn, chân trời thấp**: chân trời ở y 0.78–0.85. Trăng hoặc nhật thực ở 1/3 trên. Người nhỏ (6–12 px) ở 1/3 phải, đặt trên đường chân trời. Chữ ở giữa khung, trên nền trời tối.
- **T2 Nhà sáng đèn, góc thấp**: khối nhà chiếm 2/3 phải, cửa sổ cam (công thức 1). Bụi cây tiền cảnh gần đen. Trời góc trái trên để trống.
```
|\    .      o      .    /|      ..............................
| \___    .     .    ___/ |      ~~~~~~~~~~~~~~o~~~~~~~~~~~~~~~
|o |  \___TTTTTTTTT___/ |o|         /\    /\  ~~~   /\/\   /\  
|  |o  |  \__ o __/ |  o|  |     ~~/  \~~/  \~~~~~~/    \~/  \ 
|##|   |####\_ _/####|   |##|     /####\~~~~~/\~~~~~~/\~~~~~~  
|##|########/   \#######|##|     ~~~~~~~~~~~/##\~~~~/##\~~~~~  
###########/     \###########    ^#^^#^^#^^#^^#^^#^^#^^#^^#^^# 
```
- **T3 Phố một điểm tụ**: VP ở x 0.5, y 0.55–0.6, ngay dưới dải chữ. Dây điện, mép đường và đèn đường hội tụ về VP. Nhà hai bên làm khung. Trăng ở giữa trên.
- **T4 Núi và biển mây**: 5–6 lớp xen kẽ đỉnh núi và mây. Mặt trời ở 1/3 giữa, sau lớp xa. Hàng cây đen răng cưa chiếm 15–20% đáy khung.
```
  .     ~~~~    .      *         ##############################
     .     ~~~~~~     .     o    ##   .     .    .      .   ###
  .    TTTTTTTTTTTTTT     .      #      TTTTTTTTTTTTTTT      ##
   f      .     ~~~~~~~~~~~~~    #         .      o       .   #
  ###   ~~~~~~~~~~~~~~~~~~~~~    #    .        f #o#          #
 #####~~~~~~~~~~~~~~~~~~~~~~~    ##       ,,,,,ooooo,,,,,    ##
#######~~~~~~~~~~~~~~~~~~~~~~    ##############################
```
- **T5 Người quay lưng nhìn ra xa**: người và mỏm đá/mái nhà ở 1/3 trái dưới. Biển hoặc trời chiếm 2/3 phải. Nguồn sáng ở phía đối diện người.
- **T6 Đốm sáng giữa bóng tối**: 85–95% khung tối. Một đốm sáng (lửa trại, đèn lồng, mặt trời đỏ) ở 1/3 giữa hoặc dưới, có vũng hắt sáng trên đất. Mép khung đen liền.
- Thêm **T7 Khung trong khung** [V]: dải tối phía trên (gầm cầu, mái hiên) cùng cột tối một bên, mở ra trời sáng. Silhouette tàu hoặc người đặt trên nền sáng đó.

## 6. Kho chuyển động [M+V]
- **Camera khoá**: phase-correlation trên 16 cảnh động mạnh: 14 cảnh dịch chuyển 0 px, 1 cảnh tàu nhấp nhô ±3 px mỗi ~0.8 s, 1 cảnh (mặt nước) không kết luận được. Không thấy Ken Burns rõ.
- **Diện tích chuyển động**: 56% cảnh có < 6% pixel đổi. 30% cảnh có > 25% pixel đổi (mưa toàn khung, mặt nước, mây trôi, hoặc chuyển cảnh).
- **Nhịp hình**: 32 cảnh có khung giữ, đổi hình khoảng mỗi 3 khung video, tức **~10 fps**. 22 cảnh gần như tĩnh. Engine 12 fps là ổn.
- Danh mục chuyển động (cảnh 2 s nên mọi vòng lặp ≤ 2 s là đủ, nhưng file bán thì vẫn cần loop khít):
  | Phần tử | Cách động | Gợi ý engine |
  |---|---|---|
  | Mưa | vệt chéo 3–6 px, 2 lớp tốc độ, gợn tròn trên vũng nước | period 0.5–1 s |
  | Tuyết, bụi, đom đóm | hạt 1 px trôi chậm, đom đóm chớp tắt | period 2–4 s, lệch pha |
  | Sao | 2–5% số sao nhấp nháy 1 bậc ramp | cycle 1–3 s |
  | Mặt nước | vạch ngang lấp lánh trượt, phản chiếu đèn dài ra | colour-cycling |
  | Mây | trôi ngang 1 px mỗi 0.5–1 s, lớp xa chậm hơn | parallax |
  | Đèn, cửa sổ, lửa | nhấp nháy 1–2 bậc, lửa 3–4 tư thế | 4–8 khung |
  | Tóc, vải, lá | đung đưa 1 px | 1–2 s |
  | Cảnh lái xe | nền (đường, đèn) cuộn, xe đứng yên | scroll vô hạn |

## 7. Quy cách chữ lời bài hát [M+V]
- 4/6 clip có chữ, 2 clip chỉ có nhạc. Có chữ hay không đều được, chữ không phải yếu tố bắt buộc.
- **Kiểu chữ**: serif hiển thị, màu trắng. 3 clip dùng chữ hoa kiểu La Mã (small caps, giống họ Cinzel); 1 clip dùng serif chuyển tiếp (Title Case). Chữ vector khử răng cưa, **không phải font pixel**.
- **Gạch chân** mảnh 1–2 px (≈ 0.3% H), dài bằng dòng chữ cộng ~3% mỗi bên, nằm ở y ≈ 0.535 H. Có bóng tối rất nhẹ.
- **Kích thước và vị trí**: cao chữ hoa ≈ **0.05 H** (29/576 px, tức ~54 px ở 1080p). Dòng rộng 26–42% W. Tâm x = 0.50, **y ≈ 0.495, chính giữa khung**. Mỗi lần 1 dòng.
- **Số chữ**: 1–4 từ mỗi cụm (trung vị 3). Cảnh 2 s có 1 cụm; cảnh 3.3 s có 2 cụm.
- **Thời gian**: vào nhanh 0.1–0.2 s (fade kèm glitch nhẹ), giữ 0.8–1.5 s, ra 0.5–0.6 s (mờ dần, chữ vỡ thành lát ngang lệch vài px, rồi tan), nghỉ 0.3–0.6 s. Cụm chữ đổi theo lời hát, không đổi theo lúc cắt cảnh.
- **Đọc được là nhờ nền**: vùng giữa khung luôn tối (L < 0.35) và ít chi tiết. Muốn đặt chữ giữa thì vẽ vùng đó yên.
- [S] Cách làm của ta: chữ vẽ ở độ phân giải xuất (1920x1080), nằm trên art x6, với font serif có giấy phép **OFL** (kèm file licence trong repo; không dùng Trajan hay font thương mại). Phương án khác là tự vẽ font pixel serif cao 9 px (9/180 = 0.05 H). Trưởng nhóm chọn.

## 8. Dựng bản dọc 9:16 từ bản ngang [S]
- **Phương án chính, "thế giới vuông" 320x320**: vẽ cảnh trên canvas 320x320. Bản ngang lấy dải 320x180 (hàng 70–250), bản dọc lấy cột 180x320 (cột 70–250). Cả hai nhân x6 ra đúng **1920x1080** và **1080x1920**, không cần scale lẻ.
- Luật: điểm nhìn, nguồn sáng và dải chữ nằm trong **ô chung 180x180 ở giữa**. Hai cánh (70 px mỗi bên) chỉ chứa khung và silhouette. 70 hàng trên là trời mở rộng, 70 hàng dưới là tiền cảnh hoặc phản chiếu. T1, T3, T6 hợp nhất. T2 và T5 phải dời chủ thể vào gần giữa.
- **Phương án phụ, letterbox**: đặt khung 320x180 x3 (960x540) giữa 1080x1920, phía trên và dưới vẽ thêm trời và đất mở rộng (không làm mờ, không dải đen). Chữ đặt ở dải trên, trong `SAFE_BOX`. Chỉ dùng khi không làm lại được bố cục, vì art chỉ chiếm 28% màn hình.
- Chữ ở bản dọc: cao chữ hoa 54–64 px, tâm y ≈ 0.42–0.45 H (trên vùng nút của TikTok), rộng ≤ 876 px.

## 9. So sánh với tác phẩm hiện có (`works/*/final/final.png`) [M+V]
| | Tham khảo | rainy-desk | summer-field | payday-meme |
|---|---|---|---|---|
| Khung / độ phân giải | 16:9, ~330x186 | 9:16, 180x320 | 9:16, 180x320 | 9:16, 90x160 |
| Số màu (cụm) | đêm 24 / ngày 40 | 16 | 14 | 11 |
| % L < 0.25 | đêm 68% / ngày 5% | **1%** | **0%** | 0% |
| L p05 / p99 | đêm .09/.74 · ngày .31/.94 | **.28**/.90 | **.58**/.98 | .65/.98 |
| % C > 0.12 | ~10% | 6% | 18% | 1% |
- **rainy-desk**: cảnh "đêm" nhưng pixel tối nhất có L 0.28, nên cả hình nằm ở vùng xám giữa. Tường sọc tím ở cùng độ sáng với trời. Đèn là đĩa dither tròn và không nhuộm màu bàn hay tường. Hai rèm đỏ bão hoà kéo mắt khỏi đèn, tức là có 2 màu nhấn. Sửa: hạ nền xuống công thức 1 hoặc 6 (60% pixel L < .25), để chỉ đèn và cửa sổ sáng, cho vũng sáng ấm nhuộm mặt bàn, tường và cạnh sách, đưa rèm về ramp nền.
- **summer-field**: thiếu neo tối (pixel tối nhất có L .58), nên hình phẳng như sticker. Mây là khối trắng với 2 bậc. 18% pixel có chroma cao, vì cỏ quá xanh trên diện rộng. Sửa: thêm bóng dưới tán cây, khung cửa và bóng mây trên cỏ (L .25–.35, khoảng 5%), mây 4–5 bậc pastel, cỏ xa nhạt dần theo không khí, trời làm dải ngang.
- **Chung**: chỉ 2–3 lớp chiều sâu (tham khảo có 4–6), không có silhouette tiền cảnh đóng khung, độ chi tiết đồng đều khắp khung thay vì dồn vào điểm nhìn, số màu bằng nửa tham khảo. Khung dọc 180x320 cũng làm mất cảm giác "điện ảnh".
- **payday-meme** là thể loại meme, không áp các mục tiêu tông ở đây. Chỉ nên giữ một neo tối cho thumbnail.

## 10. Phần vượt sức vẽ bằng code, và cách lách [V+S]
- **Vượt sức (đừng thử ở v1)**: nhân vật anime chi tiết đứng gần, cao 60–150 px (cô gái tóc hồng, hiệp sĩ giáp, robot mecha, chân dung), bàn tay cận cảnh, nét vẽ "xoáy" kiểu sơn dầu, thành phố có hàng trăm toà nhà, biển hiệu chữ Nhật. Một số cảnh tham khảo còn có lưới pixel lệch (12/54), dấu hiệu resample. Cái này không nên học theo.
- Chính các cảnh tham khảo hay nhất cũng lách theo những cách sau, và ta làm được:
  - **Quay lưng hoặc nhìn ra xa** (T5): đầu, tóc và vai đơn giản là đủ, không cần mặt.
  - **Silhouette trên nền sáng**: người, tàu, cây đều chỉ là 1 màu cộng viền sáng 1 px.
  - **Người nhỏ 6–16 px** đứng giữa cảnh lớn (T1, T6).
  - **Vật thay người**: chiếc xe đỗ, chiếc ô, cửa sổ sáng, ghế trống có cốc đang bốc hơi.
  - **Mascot của nhà** thay nhân vật anime.
  - **Chi tiết dày bằng thủ tục**: nhà và cửa sổ sinh theo seed, tán lá bằng cụm noise trong ramp, biển hiệu dùng ký hiệu trừu tượng (không chữ thật, không logo).
- IP: vẫn theo luật 1. Không dựng lại cảnh, nhân vật hay bố cục cụ thể nào từ 6 clip này.

## 11. Ghi chú, mâu thuẫn và việc nên làm
- `cinematic-techniques.md` §11 đặt chữ ở trên hoặc 1/3 dưới. Với lyric edit, tham khảo đặt chữ **chính giữa** trên vùng nền tối. Đề xuất: lyric edit thì để chữ giữa, dạng bài khác thì giữ theo §11.
- Floor tối: tham khảo có p05 L ≈ 0.11, có cảnh xuống 0.06 (bị H.264 nén). Ta giữ L ≥ 0.10, và ≥ 0.13 cho mảng phẳng lớn, theo cảnh báo video ở `cinematic-techniques.md` §0.
- Số màu đo được (24–40) khớp với quyết định "32–64 màu cho cảnh cinematic". Luật ≤ 16 màu chỉ áp cho sprite.
- Nhờ kỹ sư lõi [S]: thêm các check đo ở §2 (`%L<.25`, p99, diện tích nhấn, share họ hue) vào `studio.review`, theo preset `night` / `day`.
- Giới hạn của nghiên cứu: chỉ có 6 clip, có thể cùng một người dựng; số đo có sai số do H.264; tempo chỉ là ước lượng; "điểm nhìn" đo bằng heuristic.
