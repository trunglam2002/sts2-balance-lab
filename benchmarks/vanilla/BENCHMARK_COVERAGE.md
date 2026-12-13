# Vanilla benchmark coverage · Phase 6

Vanilla Solo v0.111.1, Steam build 26655341. Phase 6 sử dụng nguyên năm scenario, HP sân thử, thứ tự địch và intent từ [Ironclad Phase 5](ironclad/BENCHMARK_COVERAGE.md). Đây là các scenario giả định với `encounter_id: null`.

| Character | Archetype và trọng tâm | Deck Early / Mid / Late | Replay |
| --- | --- | ---: | ---: |
| Ironclad | Strength, Exhaust, HP Loss, Block | 4 / 4 / 4 | 182 |
| Silent | Poison (Deadly Poison, Fumes), Shiv (Blade Dance, Accuracy), Discard/Sly (Prepared, Reflex, Tactician), Draw/Burst (Predator, Speedster) | 4 / 4 / 4 | 180 |
| Defect | Orb/Focus (Ball Lightning, Defragment, Capacitor), Frost/Defense (Glacier, Coolheaded), 0-cost/Recursion (Claw, Hologram, All for One), Energy/Power (Fusion, Charge Battery, Subroutine) | 4 / 4 / 4 | 180 |
| Regent | Stars (Solar Strike, Astral Pulse, Comet), Forge (Refine Blade, Furnace), Skill-chain (Lunar Blast, Make It So), Card Creation (Collision Course, Arsenal, Supermassive) | 4 / 4 / 4 | 180 |
| Necrobinder | Osty/Summon (Afterlife, Spur, Sacrifice), Doom (Scourge, Negative Pulse, Shroud), Soul (Reave, Devour Life, Soul Storm), Ethereal (Defile, Parse, Spirit of Ash, Pull From Below) | 4 / 4 / 4 | 180 |
| **Tổng** | **20 archetype** | **20 / 20 / 20** | **902** |

Mỗi nhân vật mới phủ 12 × 5 × 3 ô. Ironclad có cùng 180 ô chính và hai replay chiến lược thay thế. Bốn nhân vật mới dùng starting relic, 3 base Energy và 80/80 HP theo fixture chung. Mỗi stage giữ starter đặc trưng, thêm gói 3/5/7 card, giả định đã bỏ 0/1/2 Strike và ghi rõ số upgrade trong deck. Tần suất deck, xác suất nhận card và nguồn upgrade là **UNKNOWN**. Nhãn Tier A của Ironclad phản ánh cấu hình combat. Deck `block-late` vẫn giữ acquisition tier `high-roll` trong dữ liệu gốc.

| Tier | Phạm vi | Trạng thái |
| --- | --- | --- |
| A · Controlled | Starting relic, base Energy, có upgrade theo fixture, 5 scenario giả định | 60 deck, 902 replay |
| B · Developed | Giả định rõ card, upgrade, relic, nguồn Energy và giai đoạn run | UNSUPPORTED · 0 replay |
| C · High-roll | Giả định rõ rare, relic và điều kiện setup, dùng để đo ceiling | UNSUPPORTED · 0 replay |

Deck và policy là **ESTIMATED**. Số liệu của replay có input đầy đủ là **CALCULATED**. Từng handler được đối chiếu nguồn **VERIFIED** trong [Validation report](VALIDATION_REPORT.md). [Giới hạn và danh sách UNSUPPORTED](KNOWN_LIMITATIONS.md).

## Đọc kết quả

- [Dashboard](vanilla-benchmark.html) và [JSON tổng hợp](vanilla-benchmark.json) giữ từng replay riêng. Chọn nhiều archetype và giữ nguyên stage, scenario, draw class và tier để đặt các đường diễn biến cạnh nhau.
- [Silent](silent-benchmark.json) · [Defect](defect-benchmark.json) · [Regent](regent-benchmark.json) · [Necrobinder](necrobinder-benchmark.json). Mỗi JSON liên kết tới input và result đầy đủ. Deck fixtures lưu trong `<character>/decks/`.
- [Hợp đồng dữ liệu và cách dựng lại](BENCHMARK_SCHEMA.md).

## Phase 7 · Thư viện seeded

Vanilla Solo v0.111.1, Steam build 26655341. Giữ nguyên 60 deck và 902 cặp fixture Phase 5/6. Các hàng fixture và đường dẫn gốc vẫn nằm trong `replays` của JSON chung. `seeded_groups` dành cho dữ liệu mới.

| Tier | Deck | Độ phủ seeded |
| --- | ---: | --- |
| A · Controlled | 60 | 20 Mid × 5 scenario × 10 seed. Greedy và search ở 80 HP. Search có thêm hồ sơ HP gốc. Early/Late dùng fixture Phase 6. |
| B · Developed | 40 | Một Mid và một Late cho mỗi archetype. Mid 10 seed, Late 3 seed. Search ở cả hai hồ sơ HP. |
| C · High-roll | 20 | Một Late cho mỗi archetype. 3 seed × 5 scenario, cả hai hồ sơ HP. |

Các deck B/C lấy gói cùng giai đoạn từ A, bỏ thêm một Strike và thêm card phù hợp với archetype. B giả định một relic bổ sung. C giả định thêm bản sao producer/payoff và Ectoplasm. Mỗi deck công bố card thêm/bỏ, số lần upgrade, rarity, relic và điều kiện Energy. Danh sách là **ESTIMATED** theo acquisition giả định. Kết quả replay là **CALCULATED** trong evaluator; offer rate và độ phổ biến là **UNKNOWN**. B và C dùng card có sẵn trong catalog đã giới hạn. Memento Mori và Speedster giữ bản thường khi nguồn mô hình hiện tại chưa đủ để đưa upgrade vào benchmark.

Relic bổ sung có dữ liệu nguồn trong [relics.json](../../data/shared/relics.json). Anchor cung cấp 10 Block T1, Vajra cho 1 Strength, Lantern cho 1 Energy T1, Bag of Preparation thêm hai lá vào lượt mở màn, Ectoplasm thêm 1 Energy mỗi lượt. Base Energy là 3. Chi phí mất nguồn Gold của Ectoplasm được khai báo trong acquisition. Các relic và mechanic ngoài phạm vi đã xác minh là **UNSUPPORTED**.

[Mở dashboard](vanilla-benchmark.html) để lọc Tier, giai đoạn, archetype, scenario, HP và policy. [JSON chung](vanilla-benchmark.json) chứa aggregate, deck và index fixture. Thư mục [phase7](phase7/) chứa chuỗi hành động, draw order, quyết định, reshuffle và metric từng seed theo nhân vật. Xem [đánh giá policy](POLICY_EVALUATION.md) và [đỉnh Tier C](HIGH_ROLL_RESULTS.md).
