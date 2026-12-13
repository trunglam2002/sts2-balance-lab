# Sử dụng Balance Engine

Chạy từ thư mục STS2-Balance-Lab với Python 3.10 trở lên. Công cụ dùng thư viện chuẩn.

```powershell
python -B scripts/balance.py route full
python -B scripts/balance.py route cards combos
python -B scripts/balance.py inspect custom.json --references --out reports/custom-input
python -B scripts/balance.py inspect cards.md --game-version v0.111.1 --scope vanilla_solo --references --cs "CUSTOM_STRIKE=CustomStrike.cs" --out reports/import
python -B scripts/balance.py combo tests/fixtures/accuracy-shivs.json --out reports/shivs
python -B -m unittest discover -s tests -v
```

`route` trả về các file skill cần mở theo thứ tự. Master skill đọc và áp dụng chỉ dẫn chuyên biệt trong cùng phiên. `inspect` và `combo` xuất cùng dữ liệu ra `report.json`, `report.md` và `report.html`. Dùng thư mục báo cáo mới cho mỗi lần chạy.

## Nhập custom

Schema chuẩn hóa dùng chung cho cả ba bộ nhập nằm ở [custom.schema.json](sources/custom.schema.json). Các trường riêng của nguồn được giữ trong `source_attributes`.

Dạng JSON nhận mảng card hoặc object có `name`, `game_version`, `scope`, `cards` và metadata thêm. Dùng `starter_deck` làm mảng ID có thể lặp. Có thể gửi starting relic và mechanic trong metadata để agent đọc.

```json
{
  "name": "Custom",
  "game_version": "v0.111.1",
  "scope": "vanilla_solo",
  "starter_deck": ["CUSTOM_STRIKE"],
  "cards": [{"id":"CUSTOM_STRIKE", "name":"Strike", "type":"Attack", "rarity":"Basic",
             "cost":1, "damage":6, "description":"Deal 6 damage.",
             "upgrade_description":"Deal 9 damage."}]
}
```

HTML dùng `table` với hàng header. Markdown dùng bảng pipe có dấu pipe đầu và cuối mỗi dòng. Header hỗ trợ ID, Name, Cost hoặc Energy, Star Cost, Type, Rarity, Damage, Block, Hit Count, Description, Upgrade Description và cờ X. Card thiếu trường nhận `UNKNOWN`. Nhập `X` để giữ chi phí biến thiên. ID được dùng để nối nguồn C# và tham chiếu starter. Khi thiếu ID, script tạo từ tên; tên ngoài ASCII nên đi cùng ID. Với HTML và Markdown, khai báo phiên bản/phạm vi bằng CLI để có gợi ý benchmark.

C# đọc một mẫu literal `base(cost, CardType.Type, CardRarity.Rarity, ...)` ở file cung cấp, rồi báo chênh lệch theo ID được chỉ định. Script cũng ghi literal `DamageVar` hoặc `BlockVar` đơn nhất nếu có, và tên/vị trí override nhận dạng được. Kiểm tra thủ công các hàm play, upgrade, trigger và các biểu thức động. Kết quả parser không tự thay dữ liệu custom.

## Ledger combo

Khai báo `name`, `game_version`, `scope`, các giả định, `initial` và mảng `steps`. Mỗi bước có `label`, `evidence`, `status`, `spend`, `gain` và `metrics`. Có thể dùng tên tài nguyên như `energy`, `stars`, `draw_budget`, `shiv_in_hand`. Khai báo số 0 nếu đã xác minh một tài nguyên đang rỗng. Thiếu key có nghĩa UNKNOWN. Thiếu key trong spend/gain nghĩa bước không khai báo chuyển đổi tài nguyên đó. Nhập chi phí biến thiên hoặc chưa rõ dưới dạng UNKNOWN.

Script kiểm điều kiện đủ ngân sách ở đầu bước, trừ spend rồi cộng gain. Nếu có cap đã xác minh, khai báo riêng trong `caps`. Công thức metric dùng trạng thái trước bước. Ví dụ `{"base":4,"terms":{"accuracy_bonus":1},"hits":3}` tính `(4 + accuracy_bonus) × 3`. Số đầu ra là phép cộng chính xác theo công thức khai báo. Tách từng hit, target và trigger thành các bước khi chúng làm thay đổi kết quả. Thiếu điều kiện hoặc thứ tự thì đánh dấu bước UNKNOWN để dừng chuỗi. Tổng của một chuỗi thiếu bằng chứng là UNKNOWN, các subtotal phần đã tính vẫn có thể đối chiếu.

Cờ lặp chỉ so trạng thái tài nguyên đã khai báo. Với infinite cần bằng chứng khôi phục card, zone, counters, quyền thực hiện hành động và các điều kiện kết thúc. Ghi rõ setup ngoài ledger, hành động đã thực hiện, và trận đấu có còn mục tiêu sau mỗi hit hay không. [Ví dụ Accuracy và Shiv](tests/fixtures/accuracy-shivs.json)

## Quy trình full review

1. Validate input, metadata, version, scope, ID và các trường thiếu.
2. Phân tích identity, starter và vòng lặp gameplay.
3. Phát hiện archetype, vai trò card và khả năng hình thành qua từng Act.
4. Chọn vanilla reference cùng vai trò, setup, điều kiện và phiên bản.
5. Phân tích card economy, draw, Energy, rarity, floor, ceiling và overlap.
6. Phân tích resource economy, nguồn tạo, tiêu hao, giới hạn và mức độ tự tái tạo.
7. Tìm combo giữa card, relic và power, multiplier và vòng lặp.
8. Phân tích damage, Block và scaling đồng thời cho các trạng thái đại diện.
9. Phân tích Power–Cost–Risk, Breadth, Tax và SelfCover.
10. Tổng hợp vấn đề theo severity, điều kiện xuất hiện, bằng chứng và uncertainty.
11. Đề xuất thay đổi có thể kiểm tra và tác động lên từng archetype. Ghi câu hỏi dành cho playtest.

Một lối chơi có thể đánh đổi peak lấy độ ổn định hoặc khả năng phòng thủ. Dùng benchmark để hiểu đánh đổi và kiểm chứng giả thuyết. Khi phạm vi custom khác Vanilla Solo, ghi giới hạn và giữ phép đối chiếu riêng.

## Nhãn bằng chứng

| Nhãn | Khi dùng |
| --- | --- |
| VERIFIED | Bản ghi hoặc cơ chế đã đối chiếu cho đúng phiên bản và phạm vi |
| CALCULATED | Phép tính có input, điều kiện và công thức truy ngược được |
| ESTIMATED | Nhận định hoặc phép tính phụ thuộc giả định bổ sung |
| UNKNOWN | Thiếu thông tin hoặc chưa xác minh |

Gắn ID cho bằng chứng và vấn đề. Mỗi đề xuất nối về issue, entity, mechanic, combo và vanilla reference tương ứng. Mẫu ở `templates/`. Ledger dùng trạng thái `INFEASIBLE` riêng cho thất bại ngân sách đã tính được.

## Phase 4 · Combat progression and comparison

- `python -B scripts/balance.py progression scenario.json --out reports/example/trace`
- `python -B scripts/balance.py compare custom.json vanilla.json --out reports/example/pair`

A progression input carries a `name`, `comparison_budget` (game_version, scope, stage, roll, enemy_profile, base_energy, upgrades, rares, relics, prior_setup_energy, prior_setup_turns), unique `deck` instance IDs, an initial `draw_pile` permutation, optional `reshuffles` (one ordered discard permutation per reshuffle), positive `player_hp` and `enemy_hp`, `initial` resources, optional `caps`, and one to ten `turns`. Set prior setup budgets to zero and model setup actions inside the trace.

Each turn has opening `draw`, ordered `actions`, optional `end_steps`, and ordered `enemy_hits`. An action uses the combo ledger fields plus `card`, `destination` (discard, exhaust or power), optional effect `draw` and optional `setup`. Declare Block in initial resources. Record outgoing damage as a damage metric and Block as a Block gain/spend resource. Use optional `mitigation_resource` and `mitigation_cap` for flat per-hit HP reduction after Block, and `carry_resource` for Block kept. Put bonus Energy and custom triggers in the ordered authored steps. Set `horizon` and `missing_turns_reason` when the sequence is partial. Supply an `unknown` reason on a turn when its mechanics are unresolved.

The tool checks card instances, zone transitions, affordability, explicit reshuffles and remaining HP. It calculates from authored effects. Current coverage is a single target, resource steps, fixed enemy hits and a full end-turn discard. Model numbers only where supported by those rules. Dynamic intent, generated cards, Retain, damage reactions and complex trigger windows require runtime traces or a later simulator. Declare intentional exclusions in assumptions and propagate missing states as UNKNOWN.

Comparison checks declared budgets, draw and enemy schedules, and checks whether the supplied setup timelines match. Equal input budgets cannot validate archetype equivalence or representative draw frequency. See `templates/phase-4-review.md`.
