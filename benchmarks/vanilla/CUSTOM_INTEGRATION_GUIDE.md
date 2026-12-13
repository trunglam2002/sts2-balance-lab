# Đưa nhân vật custom vào Vanilla Benchmark

Scope tham chiếu là Vanilla Solo v0.111.1, Steam build 26655341. Kết quả đầu vào đã kiểm tra và replay được đánh dấu **CALCULATED**. Deck giả định dùng **ESTIMATED**, hành vi runtime thiếu đối chứng dùng **UNKNOWN**, mechanic thiếu adapter dùng **UNSUPPORTED**.

## 1. Khai báo deck và scenario

Dùng deck schema v1 với `id`, `character`, `tier`, `archetype`, `stage`, `core_cards`, `base_energy`, `starting_relic`, `additional_relics`, và `cards` chứa các hàng `{id, count, upgrade}`. Tách thay đổi game version/scope thành profile riêng. Ghi acquisition, nguồn upgrade, relic, giới hạn Energy và mechanic phải có để đánh giá archetype.

Dùng cùng `scenario` trong [vanilla-benchmark.json](vanilla-benchmark.json). Giữ enemy HP, intent, target order và horizon. Đặt `hp_profile` là `normalized` với 80/80 HP hoặc `native` với starting HP của custom, rồi chạy và báo cáo riêng.

## 2. Đăng ký model hoặc adapter

Đăng ký card hỗ trợ trong catalog tuple `(id, upgrade)`. [vanilla_replay.py](../../scripts/vanilla_replay.py) hỗ trợ các effect chuẩn và hook cho model custom kế thừa `VanillaReplay`. Các hook dành cho combat start, Energy, start/end mechanics, các lựa chọn trong action và effect riêng. `CombatReplay` giữ instance, zone, event, player HP, enemy resolution và metrics. Giữ state riêng trong `state` hoặc bổ sung quy tắc clone độc lập trong `benchmark_policy.fork` khi thêm mutable state ở nơi khác. `search` dùng hợp đồng card của `VanillaReplay` hoặc model Ironclad. Catalog custom có contract khác cần adapter cho action, target và projection.

Đối với engine riêng, cung cấp replay xác định với cùng đồ thị metric. Khi dùng converter có sẵn, giữ semantic của `hit`, `enemy_hit`, `osty_intercept` hoặc ánh xạ interception tương đương trước khi normalize. Với mitigation đặc thù, xuất giá trị đo được từ engine custom và ghi rõ công thức. Để giá trị chưa đo được là null trong bản xuất thống kê, đồng thời ghi **UNKNOWN** hoặc **UNSUPPORTED** theo nguyên nhân.

## 3. Chạy và xác minh

Dùng `compile_seeded(MyReplay, deck, scenario, seed, "search")` trong [vanilla_calibration.py](../../scripts/vanilla_calibration.py) khi adapter có interface tương thích. Hàm ghi toàn bộ quyết định và chạy replay lại từ trace độc lập. Cho phép projection xét bài trên tay, trạng thái công khai và số lá trong pile. Khi mechanic mới xem top card, ghi điểm reveal rồi lập kế hoạch lại. Giữ RNG thật chỉ trong engine chạy action. Thêm fixture cho trigger, thứ tự, zone, generation, lỗi thiếu tài nguyên và kết thúc combat.

Chạy seed 7100–7109 cho deck Mid. Với seed ít hơn, ghi n và suppress P10/P90 khi n dưới 10. So sánh deck cùng tier/giai đoạn, số card, rarity/upgrade/relic, Energy và scenario. Khi custom cần policy khác, chạy cặp trên bộ seed chung và ghi chênh lệch về chất lượng chơi. Dùng [POLICY_EVALUATION.md](POLICY_EVALUATION.md) để chọn baseline cho từng profile.

## 4. Chuẩn hóa đầu ra

Adapter xuất `normalize(result)` hoặc các trường tương đương trong [benchmark_metrics.py](../../scripts/benchmark_metrics.py). Khóa so sánh là deck, scenario, HP profile, policy, seed. Công bố setup Energy/card, Energy dư và nhiều trục offense/defense. Các kết quả damage và Block cần đi cùng HP mất, net HP mất, trạng thái kết thúc và số lượt quan sát. Xem [BENCHMARK_SCHEMA.md](BENCHMARK_SCHEMA.md) cho quy ước missing, kill turn và Doom.
