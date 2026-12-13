# Data schema

Schema JSON Draft 2020-12 nằm tại [records.schema.json](../sources/records.schema.json). Bốn định nghĩa tái sử dụng cho năm nhân vật là `card`, `relic`, `starter_deck`, `mechanics`. Mỗi file card/relic là mảng bản ghi. Bảng dùng chung như monsters, encounters, powers, orbs và ascensions giữ cấu trúc upstream để bảo toàn các trường parser.

- `id` giữ nguyên ID upstream. Lúc nối tham chiếu PascalCase với ID có gạch dưới, validator bỏ dấu phân tách và so hoa thường độc lập trong từng loại entity. ID giống nhau giữa hai loại entity có thể hợp lệ.
- Card lưu description, template, cost, cờ X, Star cost, type, rarity, target, biến, power, token reference và upgrade. `upgrade.changes` là delta thô, có thể chứa giá trị mới tuyệt đối cho cost và chuỗi delta có dấu cho stats. `upgrade.description` giữ mô tả nâng cấp nếu nguồn xuất ra.
- Card có `conditions`, `triggers`, `scaling_formula` và `execution_logic` để chứa các lớp phân tích đã xác minh. Các trường này ghi UNKNOWN nếu thiếu bằng chứng. Một số card có scaling hoặc tóm tắt logic được ghi từ description đúng build. Những quy tắc cụ thể đã kiểm có trong mechanics và phần nguyên văn trong description/template/vars.
- Relic giữ pool, rarity, description, template, notes và giá nếu có. `starter_deck.cards` giữ thứ tự và các card lặp, `starter_deck.relics` chứa ID relic.
- `mechanics.rules[].evidence` có dạng `table:ID` và trỏ về snapshot cùng build. `power_ids` và `token_ids` là liên kết được biên tập theo nhân vật.
- `UNKNOWN` biểu thị giá trị chưa xác minh hoặc thiếu trong record chuẩn hóa. `null` trong bảng upstream giữ nghĩa do parser định. Với cờ multiplayer, giá trị false mặc định biểu thị nguồn không gắn cờ.
- `data/manifest.json` gắn phiên bản cho toàn bộ tập chuẩn hóa. `export/database.json` nhúng manifest và chia khối `characters`, `shared`. Mỗi khóa của `characters` chứa bốn tài liệu JSON tương ứng.
