# Lỗi đã gặp (từ phê bình + mắt người dùng) — tự soát từng dòng trước khi giao

Mỗi khi người dùng/phê bình chỉ ra lỗi mới: thêm 1 dòng vào đây (ngắn, kèm cách sửa).

## Ánh sáng
- Vũng sáng như **bia bắn/miếng dán**: elip đồng tâm đều + viền checker → méo bán kính ±2px bằng nhiễu, mép Bayer4, lõi vũng tối hơn kính đèn, vòng ngoài pha màu lạnh của nền (không be/xám bùn).
- Quầng đèn là **đĩa phẳng** → nhiều bậc mềm, không lộ mép.
- Mặt trời có **viền vòng cam** = trông như đồng xu → bỏ viền, quầng đặc tối dần ra ngoài.
- Vật khác **sáng át nguồn nhấn** (đỉnh núi, tường) → hạ 2 bậc, chỉ giữ viền sáng 1px phía nguồn.
- Hạt ấm (tuyết/mưa) **ngoài vùng sáng** trông như tàn lửa → chỉ tô ấm trong nón sáng.
- Vật không đổ bóng (ghế dưới đèn) → thêm bóng.

## Hình khối & tay nghề
- Mây vẽ bằng **nét viền 1px** → khối có 3 sắc; viền sáng chỉ ở đỉnh hướng nguồn sáng; mây gần che viền mây xa; xoá gạch lơ lửng.
- **Dải thẳng như kẻ thước** (trời, ranh đất) → răng cưa/dither/gợn.
- Mây ti/hạt **lặp đều như mã Morse** → cụm ngẫu nhiên có seed.
- Bóng là **khối chữ nhật cạnh đứng** → theo hướng mặt phẳng; sương không cắt mất silhouette.
- Cây xa/gần **nhiễu, pixel mồ côi** → cụm liền, mũ tuyết thành đoạn liền.
- Phản chiếu như **bậc thang / viên gạch** → vệt dọc mềm, đứt quãng tự nhiên.
- **Xe máy trông nghiêng/đổ** (người dùng bắt): đầu xe chéo, thân là khối đen, không thấy bánh chạm đất → vẽ thẳng đứng nhìn ngang, 2 bánh chạm đất, yên/thân rõ; chân chống nghiêng ≤3°. Kiểm vật nhân tạo (xe, ghế, cột) có **đứng thẳng và chạm đất** không.

## Bố cục & câu chuyện
- Người/ghế/đèn **xếp hàng ngang**, không liên kết → dấu chân/đường dẫn nối nhân vật với ánh sáng; viền sáng 1px phía đèn.
- Tiền cảnh **trống** → gò/vật thể có texture; chi tiết dồn về tâm điểm (mật độ cạnh tâm ≥1.5× trung bình).
- **Không chừa chỗ chữ** hoặc chữ đè vùng rối/sáng → chừa dải tối phẳng trước khi vẽ.
- Bản 9:16: nhân vật lọt vào vùng caption TikTok / đáy chết → nâng nhân vật, có neo tối ở đáy.
- Chuyển động quá ít (<2% px) → thêm hạt sáng hơn/nhiều hơn.
