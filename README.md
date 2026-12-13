# STS2 Balance Lab 1.0.0

Bộ công cụ đánh giá nhân vật custom trong Codex. Vanilla benchmark khóa theo **STS2 v0.111.1, Steam build 26655341, Vanilla Solo**. Tham chiếu gồm Tier A (Controlled), Tier B (Developed) và Tier C (High-roll).

## Cài đặt và mở project

Giải nén hoặc sao chép cả thư mục release, kể cả thư mục ẩn .agents/. Cài Python 3.10 trở lên. Evaluator, policy và report generator dùng thư viện chuẩn, chạy offline và không cần API key. Dùng python trên Windows hoặc python3 trên Linux. Mở thư mục release làm workspace trong Codex rồi mở session mới tại root. Chạy kiểm thử trước lần dùng đầu tiên.

```text
python -B -m unittest discover -s tests -q
```

Xem [QUICKSTART.md](QUICKSTART.md) để copy prompt và [USAGE.md](USAGE.md) để chạy các lệnh chi tiết.

## Input và chế độ

Đặt file trong data/custom/<character>/<revision>/. HTML hoặc Markdown cần bảng có header. JSON có thể dùng sources/custom.schema.json. Với C#, cung cấp file của card, relic, power, starter, trigger và manifest; Codex đọc logic và có thể dùng inspect --cs để đối chiếu literal. Với DLL custom, cung cấp version và HTML hoặc manifest nếu có. Codex đọc tĩnh với decompiler cục bộ tương thích nếu môi trường có sẵn, chẳng hạn ILSpy/ilspycmd. Python evaluator xử lý dữ liệu chuẩn hóa và adapter do Codex tạo. Tách input và output giữa các revision.

- **Quick Review** đọc cardpool, relic, archetype và combo, rồi báo các vấn đề và khoảng trống. Dùng khi cần phản hồi nhanh.
- **Full Benchmark** là mặc định cho đánh giá toàn diện. Codex tạo và kiểm thử adapter, dựng deck, chạy replay, đối chiếu vanilla, đánh giá độ ổn định và trade-off, rồi thử các thay đổi có điều kiện.
- **Balance Patch** dùng report JSON hiện có làm baseline, giữ plan và seed, thử buff/nerf, rồi xuất before/after và danh sách sửa. Xem [hợp đồng adapter](docs/ADAPTERS.md).

## Đọc kết quả và benchmark lại

Mở report.html hoặc dashboard trong reports/<run>/. Đọc phạm vi, budget mismatch và evidence trước khi so số. report.md dùng để review và report.json lưu plan, seed, trace và chỉ số. VERIFIED là bằng chứng đã đối chiếu. CALCULATED là kết quả có thể tái lập trong mô hình. ESTIMATED phụ thuộc giả định. UNKNOWN đánh dấu phần còn thiếu. So diễn biến trận, setup, HP mất, Block hiệu dụng và các lần defeat/horizon trước khi dùng damage hoặc peak làm kết luận.

Khi mod đổi, thêm thư mục revision mới và chạy Full Benchmark để cập nhật plan khi pool, relic, deck hoặc phạm vi thay đổi. Dùng Balance Patch với adapter mới khi chỉ cần đo tác động lên cùng plan. Lưu baseline và kết quả mới ở hai thư mục riêng.

## Nâng cấp vanilla database

Làm trên bản sao riêng của release. Chọn commit và build đã kiểm chứng, sửa sources/snapshot.json và cập nhật sources/mechanics.json theo schema và nguồn mới. Chạy python -B scripts/update.py --download để tải dữ liệu nguồn khóa và đối chiếu schema/coverage. python -B scripts/validate.py kiểm tra deep audit khi raw cục bộ đã có. Phiên bản mới có thể cần sửa schema, fixture và handler theo drift upstream. Đổi metadata benchmark, kiểm lại card/relic/HP/scenario và policy, rồi tái tạo Ironclad, các character khác và Phase 7 theo [BENCHMARK_GAPS.md](BENCHMARK_GAPS.md). Chạy lại regression và kiểm chứng nguồn. Khi chuẩn bị chia sẻ bản sao, chạy scripts/sanitize_vanilla.py và chỉ đóng gói dữ kiện chuẩn hóa, giấy phép, metadata cùng các kết quả benchmark hợp lệ. Giữ raw cục bộ.

Xem [KNOWLEDGE_INDEX.md](KNOWLEDGE_INDEX.md), [nguồn dữ liệu](docs/DATA_SOURCES.md), [notice Spire Codex](licenses/Spire-Codex.md), [giới hạn](KNOWN_LIMITATIONS.md) và [kiểm chứng release](RELEASE_VALIDATION.md). Dữ liệu Spire Codex chịu điều khoản PolyForm Noncommercial 1.0.0. Raw, localization và hình ảnh không nằm trong gói. Trường mô tả nguyên văn được đánh dấu UNKNOWN. Dùng các ghi chú cơ chế hoặc đối chiếu nguồn cục bộ khi cần câu chữ chính xác.
