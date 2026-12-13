# Schema · Vanilla benchmark Phase 6

Phase 6 mở rộng [schema Ironclad v1](ironclad/BENCHMARK_SCHEMA.md). Deck, scenario, trace và kết quả giữ khóa `schema_version`, `game_version`, `scope`, `steam_build`. Phase 6 thêm `character` và `tier` vào deck, trace và kết quả. Dashboard thêm hai trường đó cho bản đọc Ironclad. File gốc Ironclad vẫn dùng schema pilot.

## Deck và tier

| Trường | Hợp đồng |
| --- | --- |
| `character`, `tier`, `archetype`, `stage` | Character là một trong năm nhân vật. Tier là `A`, `B` hoặc `C`. Stage là `early`, `mid` hoặc `late`. |
| `cards`, `starting_relic`, `additional_relics`, `base_energy` | Kế thừa các trường pilot. Tier A khóa starting relic, không có additional relic, 3 Energy. B/C cho phép khai báo relic và Energy đã đầu tư trong cấu hình. |
| `acquisition_assumptions` | Khai báo card thêm/bớt, rarity, upgrade budget, tần suất offer và nguồn upgrade. Với B/C cần thêm giả định nguồn relic, nguồn Energy, điều kiện có hiệu lực và độ hiếm của setup. Tóm tắt tier lưu tại `tiers`. |
| `core_cards`, `gameplay_strategy`, `trade_offs` | Danh sách card trong gói draft, policy theo gói và đánh đổi. Gói có thể chứa cả card phòng thủ, rút bài hoặc hỗ trợ. |

## Replay và kết quả

- `draw_pile` chứa thứ tự instance ban đầu. `reshuffles` lưu từng hoán vị đã dùng. `turns` chứa hành động ngoài và target được chọn. `decisions` là luồng có thứ tự gồm lựa chọn discard, recursion, mục tiêu Lightning và vị trí chèn Soul. Sly được phát lại từ hook. Verifier kiểm đủ input khi combat khép sổ.
- `core-first` đưa gói draft lên trước starter. `mixed` giữ thứ tự đã xáo toàn deck. `core-late` đặt starter trước gói draft. Ba seed cố định dùng cho ba biến thể. Dashboard đặt cạnh các lớp favorable, ordinary và unfavorable đã biên soạn của Ironclad. Chúng có cùng ý nghĩa so sánh định tính. Thứ tự bài và giả định vị trí từng lá khác nhau giữa hai phase.
- Zone và instance ID giữ theo pilot. Instance mới có dạng `CARD_ID:upgrade:created-N`. Snapshot chứa `character_state` và `delayed`. `powers` giữ instance Power để kiểm kê. Dữ liệu enemy và player ở biên cuối combat phản ánh thời điểm đóng ledger.
- Damage đo HP mất do hit. `executed_hp` lưu HP còn lại bị Doom kết liễu. `hp_lost` đo player, sau Osty. `effective_block` chỉ đếm Block đã hấp thụ hit. Osty intercept có event và sink riêng. `setup_energy` và `setup_cards` đếm Power đã chơi và card Forge được chỉ định trong gói Regent. Một card Forge có thể tạo damage hoặc Block trong cùng lượt.
- Các trường `input` và `result` của index tính từ thư mục `benchmarks/vanilla/`. Kết quả chi tiết dùng đường dẫn tương đối tới input cùng nhân vật.

## Dựng lại và kiểm thử

Từ thư mục `STS2-Balance-Lab`:

```powershell
python -B scripts/vanilla_library.py all
python -B -m unittest discover -s tests
```

Chạy từng nhân vật bằng đối số `silent`, `defect`, `regent` hoặc `necrobinder`. Dùng `unified` để dựng lại JSON và HTML tổng hợp từ các index hiện có. Script dùng evaluator và renderer của repo, chỉ ghi ra các deliverable Phase 6.

## Phase 7 · Benchmark schema v2

`schema_version` vẫn là 1 cho deck, scenario và replay. `benchmark_schema_version: 2` version hóa report tổng hợp. `replays` là index fixture cũ và có thêm `normalized_totals` với cùng định nghĩa dưới đây. Group key trong `seeded_groups` là deck / scenario / HP profile / policy. `bundle` và `bundle_key` dẫn đến mảng `{trace, metrics}` theo seed. `metrics.turns` theo thứ tự lượt, bắt đầu T1. `hp_profiles` khai báo HP từng nhân vật.

| Metric | Định nghĩa |
| --- | --- |
| raw_damage | Tổng payload trước Strength, Weak, Vulnerable, Block và giới hạn HP. Công thức động của card đã nằm trong payload. |
| modified_damage | Tổng hit đã áp modifier, trước Block và giới hạn HP. |
| actual_hp_damage | HP địch thực mất qua hit, gồm Poison. |
| overkill | Phần damage sau Block vượt HP còn lại của target trên từng hit đã thực hiện. |
| doom_executed_hp | HP bị Doom xóa ở threshold, ghi riêng khỏi actual_hp_damage. |
| kill_turn | Lượt tất cả mục tiêu chết và replay báo victory. null ở defeat/horizon. |
| block_generated / effective_block | Block đã tạo / Block thực bị trừ để chặn hit. |
| damage_mitigation_outside_block | Giảm trên hit địch đã xử lý, so với payload đã cộng Strength nhưng trước modifier; không gồm interception. |
| summon_damage_absorption | Damage Osty hấp thụ sau Block. |
| hp_recovery / self_hp_loss | HP hồi thật sau cap / HP tự mất. |
| hp_lost / net_hp_lost | HP mất gồm self-loss / HP mất trừ hồi. |
| setup_energy / setup_cards | Chi phí và số card gắn setup theo model. Ironclad tính Power; Phase 6 tính Power và card có cờ setup. |
| energy_waste | Energy dư ở cuối lượt, kể cả lượt kết thúc; đọc cùng kill turn và termination. |

T1/T3/T5/T10 là actual HP damage tích lũy tại lượt quan sát. `UNKNOWN` giữ nguyên trong từng replay. Aggregate báo `n`, median, P10/P90 nội suy tuyến tính tại chỉ số (n−1)q khi n ≥ 10. Null biểu thị giá trị chưa công bố hoặc cỡ mẫu bằng 0. `damage_milestones.*.missing` phân loại theo horizon, victory hoặc defeat, với horizon ưu tiên khi mốc nằm ngoài lịch scenario. `kill_turn.n` là số trận thắng. Tổng combat bao gồm cả trận ngắn và cần đọc cùng với `termination`.
