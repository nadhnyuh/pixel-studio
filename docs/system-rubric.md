# Bảng chấm HỆ THỐNG (art-director chấm; 10/10 = mọi mục ĐẠT)

Mỗi mục: ĐẠT / CHƯA + bằng chứng (lệnh đã chạy, file, số đo). Mục CHƯA → giao 1 vai (artist / toolsmith / editor / trend-scout / "học: <1 chủ đề hẹp>").

1. **Một quy trình đầu-cuối chạy được**: brief → artist vẽ → studio.review → art-director chấm → sửa → editor xuất 16:9 + 9:16 + gói đăng. Kiểm bằng 1 cảnh THỬ nhỏ (không phải sản phẩm), ghi lệnh + thời gian + ước lượng token.
2. **Thư viện đủ cho cảnh điện ảnh**: các helper mà 3 cảnh mẫu (snow-lamp, cloud-sea, neon-alley) phải tự viết đã nằm trong studio/parts|fx có test — tối thiểu: cây trơ cành + mũ tuyết, tuyết/mưa lặp khít nhiều lớp, phối cảnh 1 điểm (z-buffer), vệt phản chiếu đèn trên nền ướt, khối mây 3 sắc, dãy núi có phối cảnh khí quyển, vật nhân tạo đứng thẳng (xe máy nhìn ngang, ghế, cột đèn).
3. **Bộ chấm bắt lỗi đã gặp**: review kind='cinematic' cảnh báo được — vũng sáng đồng tâm đều ("bia bắn"), dải thẳng suốt khung, vật khác sáng ≥ nguồn nhấn, chuyển động <2%, vùng chữ rối/sáng, orphan có mask FX. Mỗi check có test với ảnh tổng hợp.
4. **Skill khớp đội & model**: .claude/agents/* (art-director opus, artist sonnet, toolsmith sonnet, editor haiku, trend-scout haiku) + skills pixel-draw/make-post/pack-assets/trend-scout cập nhật đúng 16:9-master, lyric-edit, lean mode; không skill nào bắt đọc docs/research toàn văn.
5. **Nối phiên**: HANDOFF.md + trạng thái từng tác phẩm đủ để phiên mới tiếp tục mà không đọc lại lịch sử; quy trình "hết token giữa chừng" không mất việc (commit sớm, lead push).
6. **Định mức token**: quy trình mục 1 có ngân sách ghi rõ theo vai và ước lượng thực tế cho thấy 1 sản phẩm (≥9/10 của art-director) vừa trong 1 phiên ~5 giờ.
7. **Chất lượng đầu ra của quy trình**: cảnh thử ở mục 1 đạt ≥8/10 art-director sau ≤3 vòng (bằng chứng hệ thống đủ sức; sản phẩm thật làm ở phiên dự án).
8. **Sạch & an toàn**: pytest xanh; ipguard trong make-post/pack-assets; không AI tạo ảnh ở bất kỳ đâu; README/CLAUDE.md đúng thực tế.
