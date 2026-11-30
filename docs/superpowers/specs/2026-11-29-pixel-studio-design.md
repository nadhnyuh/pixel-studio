# Pixel Studio — thiết kế

Ngày: 2026-11-29 · Trạng thái: chờ duyệt

## 1. Mục đích (vì sao)
Người dùng muốn một hệ thống **làm content hình ảnh để kiếm tiền, ít rủi ro bản quyền**:
- Chữ trên hình và caption: **tiếng Anh** (khán giả quốc tế).
- Khung chuẩn: **ngang 16:9 (320×180, ×6 = 1920×1080)**, xuất thêm bản dọc 9:16. Phong cách đích: cảnh pixel điện ảnh, tông màu chủ đạo + 1 nguồn sáng nhấn (người dùng chốt 2026-11-30, theo clip mẫu; xem docs/research/reference-study.md).
- Đưa gợi ý chữ ("cảnh kiểu Ghibli: đồi cỏ, nhà đỏ") hoặc một ảnh tham chiếu → ra tranh pixel art đẹp, nhìn là hiểu ngay.
- Dùng tranh đó làm content TikTok (ảnh hoặc video lặp, tuỳ trend), khung chữ kiểu "how it feels…".
- Kiếm tiền theo 2 hướng: **(1)** kênh TikTok với nhân vật/thế giới riêng; **(2)** bán bộ asset pixel (sprite, tileset, nền lặp, wallpaper) trên itch.io/Gumroad.
- Người dùng dành ~5 giờ/ngày, tự đăng bài, tự nhắn tin với khách. Claude làm nội dung + công cụ.
- Làm **mới từ đầu**, độc lập với repo `pixel-portal` (người dùng chọn). Không phụ thuộc code cũ.

## 2. Mục tiêu / không làm / phản mục tiêu
**Mục tiêu**
- G1 Máy vẽ: chữ → pixel art; ảnh → pixel art (chuyển + chỉnh tay); ra ảnh tĩnh và video lặp liền.
- G2 Dây chuyền content: trend → ý tưởng → vẽ → xuất 9:16 có chữ → gói đăng bài (file + caption + hashtag).
- G3 Đóng gói shop: xuất bộ asset + mô tả sản phẩm + giấy phép sử dụng.
- G4 Nhận diện kênh: 1 nhân vật linh vật + 1 bảng màu "nhà" + 1 font pixel dùng xuyên suốt.

**Không làm (giai đoạn này)**
- Tự đăng lên TikTok, cào dữ liệu TikTok.
- Gọi API tạo ảnh AI trả phí (để dành nâng cấp sau nếu chất lượng chưa đủ).
- Nhận đặt vẽ chân dung theo đơn (hướng 3 đã bỏ).

**Phản mục tiêu (chạy được nhưng vẫn là thất bại)**
- Content kiếm tiền có nhân vật/tên thương hiệu của người khác (Goku, Ghibli, Pokémon…).
- Tranh trông như "ảnh bị vỡ hạt" thay vì pixel art thật (nét sạch, màu ít, có chủ đích).
- Mỗi bài một phong cách → kênh không có nhận diện.
- Mỗi lần vẽ Claude phải viết lại engine thay vì dùng thư viện có sẵn.

## 3. Ràng buộc (dữ kiện)
- Container cloud bị xoá sau phiên → mọi thứ sống trong repo GitHub mới `pixel-studio` (người dùng tạo và cấp quyền push). Commit sớm, thường xuyên.
- Có sẵn: Python 3, Pillow 13, numpy 2.5, ffmpeg 6.1. Không có scikit-learn → k-means tự viết bằng numpy.
- TikTok: 9:16, 1080×1920; video 30fps.
- Claude "nhìn" được ảnh PNG (đọc file ảnh) → dùng cho vòng tự soát.
- Claude không tự chạy liên tục; mỗi việc do người dùng gọi (hoặc lịch hẹn giờ nếu muốn).

## 4. Các hướng đã cân nhắc
| Hướng | Đánh đổi | Kết quả |
|---|---|---|
| A. Tự vẽ bằng code (thư viện hình khối, màu, dither) | Đúng chất, sáng tác tự do; chậm, chất lượng không đều | Dùng cho chế độ "chữ → tranh" |
| B. Chuyển ảnh tự động (thu nhỏ + gom màu + làm sạch) | Nhanh, sát ảnh; chỉ khi có ảnh, dễ ra "ảnh vỡ hạt" | Dùng làm bước 1 của chế độ "ảnh → tranh" |
| **C. Kết hợp A+B + vòng tự soát** | Tốn công dựng ban đầu nhất; chất lượng ổn định nhất | **Đã chọn** (người dùng chốt) |
| D. API tạo ảnh AI (kể cả chỉ phác bố cục) | Nhanh; nhưng mất lợi thế "No AI", quyền tác giả yếu | **Loại bỏ** (người dùng chốt 2026-11-30) |
| Xây tiếp trên `pixel-portal` | Tận dụng 4 tập có sẵn | Người dùng chọn làm mới từ đầu |

## 5. Phần người dùng đã quyết
- Cách C; hướng kiếm tiền 1 + 2; ảnh hay video **tuỳ trend từng bài**; không nhất thiết pixel art nếu trend cần khác, nhưng pixel art là mặc định.
- Làm theo kiểu "đội": mỗi vai một việc (mục 7).

## 6. Thiết kế
### 6.1 Cấu trúc repo
```
pixel-studio/
  studio/              # thư viện Python
    palette.py         # bảng màu: "nhà" + bộ theo không khí (ấm, đêm, pastel…), file JSON
    canvas.py          # lưới pixel, hình cơ bản, gradient dither, viền, đổ bóng, chống "pixel mồ côi"
    parts/             # thư viện chi tiết dùng lại: cây, mây, nhà, nước, núi, nhân vật mẫu…
    scene.py           # cảnh = các lớp (trời → xa → gần → nhân vật → hiệu ứng)
    convert.py         # ảnh → pixel: crop/thu nhỏ, k-means, ép bảng màu, làm sạch viền, dither tuỳ chọn
    animate.py         # khung hình = hàm của t; kiểm tra lặp liền (khung cuối khớp khung đầu)
    font.py            # font pixel riêng: a–z, A–Z, 0–9, dấu câu + dấu tiếng Việt
    export.py          # phóng nearest-neighbor; PNG, GIF, MP4 (ffmpeg); bố cục 9:16 + chữ
    review.py          # ảnh soát: kích thước gốc, cỡ thumbnail điện thoại, bảng màu, cảnh báo
    ipguard.py         # danh sách tên nhân vật/thương hiệu cấm trong bài kiếm tiền
  works/YYYY-MM-DD-<slug>/   # mỗi tác phẩm: brief.md, scene.py, out/ (bỏ qua git trừ bản cuối)
  ideas/YYYY-Www.md    # ý tưởng hằng tuần từ trinh sát trend
  shop/<pack>/         # bộ asset đã đóng gói + mô tả + LICENSE
  brand/               # linh vật, bảng màu nhà, font, mẫu khung chữ
  .claude/skills/      # pixel-draw, trend-scout, make-post, pack-assets
```

### 6.2 Máy vẽ (G1)
- **Chữ → tranh:** Claude viết một `scene.py` ngắn dùng thư viện (không viết lại engine). Cỡ mặc định: cảnh dọc 180×320 (×6 = 1080×1920), sprite 32×32/64×64.
- **Ảnh → tranh:** `convert.py` ra bản nháp → Claude chỉnh tay (gộp màu, vẽ lại viền, bỏ chi tiết thừa) → bản cuối.
- **Vòng tự soát (bắt buộc trước khi giao):** render → xem ảnh soát → kiểm checklist: hình dáng đọc được ở cỡ thumbnail; ≤ N màu; không pixel mồ côi; chữ đọc được trên điện thoại; video lặp không giật → sửa → tối đa 3 vòng, rồi giao kèm ghi chú điểm yếu còn lại.
- Fan art (Goku…) vẫn vẽ được nhưng gắn nhãn "cá nhân, không đăng kiếm tiền"; `ipguard` chặn khi xuất gói đăng bài/shop.

### 6.3 Dây chuyền content (G2)
1. `trend-scout`: tìm web (TikTok Creative Center, bài tổng hợp trend, hashtag) → `ideas/` 10 ý/tuần: hook, câu chữ, dạng (ảnh/carousel/video lặp), vì sao đang hot, rủi ro bản quyền. Trend lấy qua web nên trễ vài ngày — ghi rõ ngày nguồn.
2. Người dùng chọn ý → `pixel-draw` vẽ.
3. `make-post`: xuất `works/.../final/` gồm file đăng (MP4 hoặc bộ PNG carousel), bản không chữ, caption + hashtag (tiếng Anh — kênh nhắm khán giả quốc tế, người dùng chốt 2026-11-29), ảnh xem trên khung điện thoại.

### 6.4 Shop (G3)
`pack-assets` gom tác phẩm/parts thành gói: PNG gốc + bản phóng, sprite sheet, nền lặp MP4/GIF, wallpaper điện thoại/máy tính, ảnh preview, mô tả sản phẩm, `LICENSE` (giấy phép thương mại của người dùng). Chỉ đóng gói tranh qua được `ipguard`.

### 6.5 Nhận diện kênh (G4)
Trước bài đầu: Claude vẽ 3 phương án linh vật + bảng màu nhà; người dùng chọn bằng mắt. Mọi bài sau dùng linh vật/bảng màu/font này.

## 7. Đội (khi xây)
Claude là trưởng nhóm, chia việc cho trợ lý (subagent), duyệt từng phần:
| Vai | Phần việc |
|---|---|
| Kỹ sư lõi | canvas, palette, export, font, animate |
| Kỹ sư chuyển ảnh | convert + review |
| Hoạ sĩ | parts/, brand (3 phương án linh vật), 5 tranh mẫu để thử |
| Trinh sát + đóng gói | skill trend-scout, make-post, pack-assets, ipguard |

## 8. Thành công trông như thế nào
- Từ 1 câu gợi ý → bài đăng sẵn sàng trong ≤ 30 phút làm việc của Claude.
- 5 tranh mẫu (gồm 1 cảnh "đồng quê kiểu hoạt hình Nhật" không dùng tên Ghibli, 1 từ ảnh người dùng gửi) được người dùng duyệt bằng mắt.
- 1 gói asset đầu tiên sẵn sàng đăng bán.

## 9. Để lại cho người xây
Nội dung bảng màu, chi tiết thư viện parts, API nội bộ, thuật toán làm sạch viền, cấu trúc test.
