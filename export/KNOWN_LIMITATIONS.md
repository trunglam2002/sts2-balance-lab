# Known limitations

- Độ đầy đủ được đo so với cardpool và relic pool của snapshot. Trường phân loại event/shared giữa hai parser có thể khác nhau. Relic scope và điều kiện xuất hiện cần kiểm riêng trước khi chọn mẫu phân tích.
- Chỉ card, relic và potion có nhãn multiplayer hoặc pool ngoài cohort mới bị lọc theo metadata. Các danh mục hỗ trợ chung như power, intent, encounter và token có thể chứa model nội bộ hoặc biến thể chưa xác minh khả năng xuất hiện trong Solo.
- Mô tả nâng cấp có thể thiếu dù footprint nâng cấp tồn tại. Một số delta đổi cost hoặc keyword, số khác tham chiếu biến runtime. Tất cả trường hợp thiếu mô tả được giữ UNKNOWN, cùng delta upstream nếu có.
- Chưa có DSL hoặc code thực thi đầy đủ đúng build cho toàn bộ card. Giới hạn tài nguyên chưa kiểm chứng, thứ tự hook, điều kiện ẩn, generated token động, độ ưu tiên AI và công thức runtime thiếu bằng chứng được coi là UNKNOWN.
- Spire Archive được dùng cho diff. Version của hai bảng character và mechanics Archive chưa xác minh riêng. Các trường thay đổi có thể do cách render màu, markup, đổi tên pool hoặc cách parser lấy số liệu.
- Lần thu thập này kiểm chứng bằng nguồn công khai. Chạy thử trực tiếp trên game build 26655341 và đọc bộ assembly tương ứng vẫn là phần chưa xác minh.
