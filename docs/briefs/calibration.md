# Hiệu chỉnh thang chấm theo mắt người dùng (2026-11-30, v1)

Nguồn: 8 lựa chọn cặp "đẹp hơn" của người dùng (không chuyên). Chuẩn là lựa chọn, KHÔNG phải nhãn "cao/thấp" của người tìm ảnh (2/4 cặp ref ngược nhãn).
Kết quả: r4>r5 · r6>r3 · r7>r8 · r1>r2 · snow-lamp>r4 · neon-alley>r2 · pier-lantern>r3 · neon-alley>r6.

## Xu hướng ưa thích (hướng, không phải luật)
1. **Có chuyện để nhìn thắng cảnh trống**: 3/3 tranh nhà (có người + nguồn sáng + bối cảnh) thắng mọi nền game đối đầu, kể cả nền được vẽ kỹ (r6).
2. **Tương phản họ màu thắng đơn sắc**: thắng = xanh trời+lục+vàng (r4), xanh mây+cam đèn (r1), xanh đêm+cam neon (neon-alley). Thua = cả khung một tông: cam-nâu (r5), magenta mù (r2), teal tối (r8).
3. **Bầu trời có vật thể** (mặt trời, khối mây có khối, sao) thắng trời phẳng/sương đều (r4, r1, r6 đều có; r2, r8 không).
4. **Đọc được ngay > tay nghề**: r4 (mặt trời đồng xu, núi phẳng 2 sắc) thắng r5 (tia sáng, dither, tán cây kỹ). Mắt người dùng ít phạt lỗi kỹ thuật nhỏ nếu hình rõ, sáng, vui mắt.
5. **Vẽ tay > hình học phẳng**: r3 (khối chữ nhật kiểu vector) thua cả r6 lẫn pier-lantern; r8 (silhouette trống) thua r7 (núi, cây, đá, hoa).
6. Độ sáng tổng KHÔNG quyết định: neon-alley tối thắng r6 sáng ấm. Mood tối được, miễn có điểm sáng tương phản và tâm điểm.

## Người dùng thưởng / phạt
- Thưởng: tâm điểm có người/nguồn sáng; ≥2 họ màu lạnh-ấm; trời có mây/sao/mặt trời; khung hình rõ lớp; chi tiết tự nhiên (đá, hoa, cây).
- Phạt: đơn sắc toàn khung; lớp trống/silhouette phẳng; khối hình học kiểu vector; nhiễu không thành hình.
- Ít phạt (so với checklist AD): quầng đồng tâm, mặt trời đồng xu, dither thô — vẫn sửa, nhưng mỗi lỗi chỉ trừ ≤0.5.

## Quy đổi điểm
- 4/10 = nền game phẳng/đơn sắc/trống, thua cặp: r3, r8, r2, r5.
- 5/10 = nền game ổn, thắng nền yếu nhưng không tâm điểm: r4, r1, r6, r7.
- 6/10 = tranh nhà thắng mốc 5 trong cặp: snow-lamp, neon-alley (pier-lantern ≥5, chỉ thắng r3).
- 7/10 = 6 + qua hết checklist bắt buộc (nguồn sáng, người, cây, chiều sâu). 8 = đăng được ngang clip mẫu (giữ định nghĩa critic-lean).
- 9/10 CHƯA định nghĩa được: không có ref đỉnh. Không cho 9 trước khi có cặp so với tranh đỉnh.
- Lỗi checklist vẫn trừ, nhưng không kéo tranh có tâm điểm + tương phản màu xuống dưới 6.

## Giới hạn dữ liệu
8 cặp, 1 người, không lặp lại, không cặp tranh nhà vs nhau → chỉ kết luận HƯỚNG, không phải thang tuyệt đối; cloud-sea chưa được so cặp nào. Ref chỉ là nền game (thiếu nhân vật theo thiết kế) nên điều 1 có thể là thiên kiến mẫu. Hiệu chỉnh lại khi có ≥8 cặp mới, gồm tranh nhà vs nhau và vs tranh đỉnh.

## Credit (dùng nội bộ, không phát hành ảnh)
r1, r2 Skyline Background — FabinhoSC — CC0 · r3 City Parallax — Gustavo Saraiva — CC0 · r4 Mountain at Dusk, r5 Forest Background, r6 Warped Ocean View — ansimuz — CC0 · r7 Retro Pixel Art Mountain Background — CraftPix.net — OGA-BY 3.0 · r8 City Scrollable Background — Quantiset — CC0. Nguồn: OpenGameArt.
