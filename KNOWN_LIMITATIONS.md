# Known limitations

- Benchmark khóa theo Vanilla Solo v0.111.1. Card thiếu description upgrade, phân loại relic chưa thống nhất và state machine quái thiếu được mô tả trong [giới hạn dữ liệu](docs/KNOWN_LIMITATIONS.md).
- HTML và Markdown cần bảng card có header. Nội dung tự do, UI dựng bằng JavaScript, bảng ghép ô và biểu tượng chi phí không có text cần chuyển thành cột dữ liệu trước. Logic C# phức tạp và xử lý macro cần đọc thủ công. Parser báo literal nhìn thấy và trạng thái runtime UNKNOWN.
- Gợi ý vanilla dùng trường đã biết, ưu tiên type và độ gần của số in trên card. Các tương tác và sức mạnh thực chiến cần so theo vai trò, targeting, rarity, secondary cost và các điều kiện setup.
- Ledger dùng chuyển đổi do người lập scenario khai báo. Nó theo dõi ngân sách và tính công thức tuyến tính/hit count trước modifier ngoài mô hình. Trigger, shuffle, thứ tự modifier, làm tròn, cap, targeting và repeatability đầy đủ cần bằng chứng riêng.
- Test research tái lập ba chuỗi có điều kiện từ tệp gốc. Các con số nhạy với ordering, tiền giả định hoặc động học turn-by-turn có trạng thái UNKNOWN cho tới khi xác minh.
- Các skill được kiểm tra frontmatter, đường dẫn và kết quả định tuyến. Chất lượng suy luận và lựa chọn skill từ prompt tự nhiên cần xác minh trong một phiên Codex mới với dự án làm working directory.
