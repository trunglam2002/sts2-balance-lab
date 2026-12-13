# Schema benchmark Ironclad

Bản 1 · Vanilla Solo · v0.111.1 · Steam build 26655341. Các fixture có `schema_version`, `game_version`, `scope` và `steam_build` để khóa phiên bản.

| Đường dẫn | Hợp đồng |
| --- | --- |
| `decks/<id>.json` | Deck có `cards` gồm `id`, `count` nguyên dương và `upgrade` 0 hoặc 1. Tách hai dòng khi cùng ID có cả bản base và bản nâng cấp. Metadata lưu giai đoạn, archetype, tier, relic, Energy, vai trò card, giả định access, strategy, setup và trade-off. |
| `scenarios/<id>.json` | `kind: synthetic`, `encounter_id: null`, 1–10 lượt, HP/Max HP người chơi, `enemy_order` và 1–3 địch. Mỗi địch có HP, Block, Strength, Weak, Vulnerable và một intent mỗi lượt với mảng `hits` theo thứ tự và `block` sau khi reset. |
| `replays/authored-plans.json` | Nguồn biên soạn gồm seed, prefix draw và danh sách hành động đã viết theo lượt. Alias ở `scripts/ironclad_cards.py`. Ký hiệu `+` là nâng cấp, `/alias` là chọn Exhaust, `@id` là chọn địch. Mục tiêu mặc định A theo quy ước biên soạn. Chuỗi rỗng kết thúc lượt mà không đánh bài. |
| `replays/<id>.json` | Input đầy đủ gồm ID deck, scenario, draw, strategy, thứ tự draw từ đầu, từng hoán vị reshuffle và `turns`. Mỗi action có instance `card`, `target` cho card chọn địch và `exhaust` cho lựa chọn của Burning Pact nếu có. |
| `results/<id>.json` | Kết quả chi tiết, snapshot trước lượt và sau mỗi event, từ đầu trận tới thắng, thua hoặc horizon. `after` lưu HP, Block, Energy, powers, trạng thái địch và sáu zone. `powers` trong zones lưu instance đã rời vòng rút để kiểm kê. |
| `ironclad-benchmark.json` | Metadata, toàn bộ deck và scenario, số liệu tổng hợp, hàng số liệu từng lượt và liên kết input/output tương đối từ thư mục pilot. |
| `ironclad-benchmark.html` | Bản báo cáo tự chứa, có bộ lọc giai đoạn, draw và scenario, biểu đồ và bảng đối chiếu. |

Instance ID có dạng `CARD_ID:upgrade:copy` với copy bắt đầu từ 1 trong từng nhóm. Verifier kiểm kê toàn bộ instance sau mỗi event. Target và Exhaust choice ràng buộc theo trạng thái tại thời điểm thao tác. Khi cần reshuffle, input phải là hoán vị chính xác của discard đang có.

## Số liệu

| Trường | Cách tính |
| --- | --- |
| Damage | HP thật mất của địch, sau modifier và Block, có giới hạn theo HP còn lại. Từng hit lưu số gốc, số sau modifier, Block hấp thụ, HP mất và overkill. |
| Damage milestone | Damage tích lũy đến hết lượt tương ứng. Dùng UNKNOWN khi mốc vượt horizon hoặc không còn lượt quan sát do trận đã kết thúc. `milestone_reasons` ghi nguyên nhân. |
| Peak và kill | `peak_turn_damage` và `peak_hit_damage` đo sát thương vào HP. `kill_turn` là lượt thắng toàn trận, `null` nếu chưa thắng. |
| Block | `block_gained` là Block tạo trong lượt, `block_before_enemy` là Block đang có trước pha địch, `effective_block` là phần Block thực sự hấp thụ hit. |
| HP | `hp_lost` gồm mất do hit địch và tự mất. `self_hp_lost` là phần tự mất. `net_hp_lost = hp_lost - hp_recovered`. |
| Energy và setup | `energy_spent` là chi phí card. `energy_wasted` là Energy dư tại ranh giới lượt, gồm cả khi combat kết thúc. Resource sinks phân biệt Energy hết lượt và Energy dư cuối combat. `setup_energy` và `setup_cards` đếm các Power card đã chơi. |
| Tài nguyên | `generated` và `consumed` cộng gain/loss có event như Energy, HP, Strength, debuff, Block, draw và Exhaust. Block hết hạn được ghi là consumed. |
| Damage và defense | Cùng nằm trên một hàng mỗi lượt, với kết quả ở cùng chuỗi, cùng scenario và cùng số lượt quan sát được. |

`VERIFIED` chỉ bằng chứng từ snapshot hoặc logic local đã đối chiếu. `CALCULATED` chỉ giá trị tính được từ input và handler. `ESTIMATED` chỉ thiết kế deck, tình huống và lựa chọn chủ quan. `UNKNOWN` chỉ dữ liệu hoặc bằng chứng còn thiếu. `UNSUPPORTED` chỉ tổ hợp ngoài hợp đồng verifier. Nguồn bằng chứng và các giới hạn ở [VALIDATION_REPORT.md](VALIDATION_REPORT.md).

