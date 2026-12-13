# Giới hạn · Vanilla benchmark Phase 6

- Scenario **ESTIMATED**. Năm lịch intent cố định, 80/80 HP cho cả năm nhân vật, tất cả địch là mục tiêu chính. Chênh lệch HP gốc của nhân vật, encounter và Ascension thực nằm ngoài phạm vi.
- Ba replay draw là các mẫu có chủ đích. Policy ưu tiên package, phòng thủ, mục tiêu và tài nguyên theo trạng thái đang thấy. Ironclad dùng chuỗi biên soạn Phase 5. Chênh lệch giữa hai replay có thể phản ánh policy, mục tiêu Lightning, vị trí Soul hoặc thứ tự draw. Các replay dùng để so sánh kết quả trong từng giả định. Giá trị kỳ vọng, phân phối và sức mạnh chung của nhân vật là **UNKNOWN**.
- **UNSUPPORTED** · Tier B/C, relic phụ, base Energy khác 3, encounter thật, co-op, potion, enchantment, X-cost hoặc X-Stars, đa mục tiêu kiểu đồng đội và các thẻ ngoài catalog của gói. Các nhóm nổi bật ngoài benchmark gồm Burst nhân đôi Skill, Sly gắn động, orb Dark/Glass và hiệu ứng random orb, tạo card ngẫu nhiên từ pool, transform, Seeking Edge/Parry/Sword Sage, Doom lên chính mình, Eidolon và tác động sau combat lên deck hoặc phần thưởng. Các nhánh đó chưa có kết quả mô phỏng.
- Các RNG decision đã lưu là kết quả giả định có thể kiểm lại. Tương quan giữa stream RNG, seed run và hành vi trình tạo số của Steam build là **UNKNOWN**.
- Lethal kết thúc trace tại biên đang mô phỏng. Dọn combat, tính thưởng và callback hình ảnh nằm ngoài hợp đồng. Phase 6 dùng bằng chứng code tĩnh và kiểm thử Python. Độ khớp thời gian và kết quả với log combat chạy thực trong game là **UNKNOWN**.
- Doom threshold được báo cả dưới dạng kill turn và `executed_hp`. So sánh damage cần đọc cùng hai trường này. Setup Energy bao gồm các hành động tạo giá trị nhiều lượt đã đánh dấu. Resource economy có thể chứa các tài nguyên cumulative như Forge và số card tạo ra, cùng các sink như Energy dư và Osty HP.

## Phase 7

- Các scenario vẫn là năm mẫu tổng hợp cố định. Enemy intents và lịch ra đòn có sẵn trong fixture. **UNKNOWN** cho encounter thật và hành vi của người chơi.
- Search dùng ba bước mỗi quyết định, beam width 3, tối đa 30 action projection. Search thực thi một action rồi đánh giá lại. Lựa chọn discard, Exhaust và retrieval dùng heuristic. Draw dự phóng số lá có thể rút và giá trị cơ hội, sau đó kết thúc nhánh. Nhánh dùng mục tiêu đại diện cho Lightning và vị trí chèn token đại diện. Mô hình có thể bỏ lỡ các chuỗi dài, chọn sai thời điểm setup hoặc đánh đổi lợi ích ở các lượt sau.
- Chỉ so sánh policy theo cùng deck, scenario, HP profile và seed. Seed chung ghép opening shuffle và các stream RNG. Khi hành động làm thay đổi discard hoặc số lần gọi RNG, các outcome tiếp theo có thể khác.
- Standard HP dùng 80/80. HP gốc dùng starting HP của từng nhân vật. Các kết quả trong hai profile cần phân tích riêng. Các lần chạy cùng HP có thể dùng cùng kết quả xác minh.
- Damage T1/T3/T5/T10 chỉ tính những trận đã quan sát mốc. Trận dừng sớm và scenario có horizon ngắn tạo mốc thiếu. Kill turn là thống kê có điều kiện trên các trận thắng. Totals tính toàn bộ lượt đã quan sát, nên so HP mất và damage cùng kết thúc trận và kill turn.
- Chỉ công bố P10/P90 khi ít nhất 10 giá trị quan sát hợp lệ. Nhóm Late dùng ba seed thăm dò. Quantile là mô tả mẫu deck/policy/scenario/HP. Acquisition odds, population percentiles và giới hạn tuyệt đối của Tier C là **UNKNOWN**.
- **UNSUPPORTED** gồm relic ngoài danh sách Phase 7, Innate của Speedster+, upgrade Memento Mori có trường dữ liệu mâu thuẫn, và các card/trigger chưa có model. Meta-effect mất Gold của Ectoplasm chỉ được ghi trong acquisition.
- Các bộ đếm mới lấy từ event ledger. HP của Osty bị hấp thụ tính riêng. Trường giảm damage ngoài Block đo giảm sát thương trên các hit đã xảy ra, thí dụ Weak. Sát thương tránh được bằng lethal chỉ thể hiện gián tiếp qua kết thúc và HP mất.
