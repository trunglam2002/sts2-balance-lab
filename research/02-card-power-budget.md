# Card Power Budget

> Bản tái dựng từ báo cáo Deep Research đã lưu; không phải bản sao file con gốc. Snapshot v0.111.1, build 26655341, Vanilla Solo. Không có playtest.

Mình đã tạo static power-budget theo rarity/cost từ toàn bộ cardpool. Đây chỉ là baseline cho những card có `damage` hoặc `block` số trực tiếp; nó **không định giá Poison, Doom, Orb, Forge, Stars, draw, Exhaust hoặc multiplier**. Chính vì vậy median damage/E của Rare đôi khi thấp hơn Common/Uncommon: nhiều Rare mua một engine chứ không mua raw damage.



## Thống kê tái tính từ snapshot (CALCULATED)

Recomputed from normalized cards.json; numeric raw field / positive printed cost; no hit count, target, condition, star cost, upgrade or other effects adjustment. Missing excluded; not a net card power score.

| Rarity | Cost | Metric | N | Min | Median | Max |
|---|---:|---|---:|---:|---:|---:|
| Ancient | 1 | damage_field_per_energy | 2 | 10.00 | 15.00 | 20.00 |
| Basic | 1 | block_field_per_energy | 6 | 5.00 | 5.00 | 8.00 |
| Basic | 1 | damage_field_per_energy | 6 | 6.00 | 6.00 | 6.00 |
| Basic | 2 | damage_field_per_energy | 1 | 4.00 | 4.00 | 4.00 |
| Common | 1 | block_field_per_energy | 18 | 3.00 | 6.00 | 9.00 |
| Common | 1 | damage_field_per_energy | 39 | 0.00 | 7.00 | 13.00 |
| Common | 2 | block_field_per_energy | 4 | 3.00 | 4.50 | 8.00 |
| Common | 2 | damage_field_per_energy | 7 | 1.50 | 3.00 | 9.00 |
| Common | 3 | damage_field_per_energy | 1 | 9.00 | 9.00 | 9.00 |
| Rare | 1 | block_field_per_energy | 3 | 0.00 | 1.00 | 10.00 |
| Rare | 1 | damage_field_per_energy | 10 | 2.00 | 9.00 | 21.00 |
| Rare | 2 | block_field_per_energy | 1 | 15.00 | 15.00 | 15.00 |
| Rare | 2 | damage_field_per_energy | 11 | 0.00 | 4.00 | 12.00 |
| Rare | 3 | damage_field_per_energy | 6 | 0.00 | 6.17 | 8.33 |
| Rare | 5 | damage_field_per_energy | 1 | 4.80 | 4.80 | 4.80 |
| Rare | 9 | damage_field_per_energy | 1 | 3.67 | 3.67 | 3.67 |
| Uncommon | 1 | block_field_per_energy | 15 | 0.00 | 6.00 | 15.00 |
| Uncommon | 1 | damage_field_per_energy | 25 | 0.00 | 8.00 | 35.00 |
| Uncommon | 2 | block_field_per_energy | 7 | 3.00 | 5.50 | 6.00 |
| Uncommon | 2 | damage_field_per_energy | 11 | 2.50 | 6.50 | 7.50 |
| Uncommon | 3 | block_field_per_energy | 2 | 4.33 | 4.67 | 5.00 |
| Uncommon | 3 | damage_field_per_energy | 7 | 3.33 | 6.00 | 10.67 |
| Uncommon | 4 | damage_field_per_energy | 2 | 6.75 | 9.88 | 13.00 |
