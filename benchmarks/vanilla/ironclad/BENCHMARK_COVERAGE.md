# Coverage pilot Ironclad

12 deck, 5 scenario, 180 replay ghép đủ ma trận và 2 replay đối chứng. 24 Card ID đã xuất hiện trong ít nhất một action. Bash được chơi 169 lần trên 120 replay. Có 987 lượt quan sát, 48 thắng và 134 tới horizon. Nhánh thua có unit test riêng.

| Scenario | Lượt | Enemy HP / Block đầu | Nhiệm vụ |
| --- | ---: | --- | --- |
| Frontload | 3 | A 52 / 0 | Burst ngắn, lethal và hồi cuối trận |
| Scaling | 10 | A 450 / 0 | Chi phí Power, tốc độ tích lũy và payoff |
| Heavy-hit defense | 5 | A 150 / 0 | Hit đơn lớn theo nhịp 12/24/8/30/16 |
| Multi-hit defense | 5 | A 150 / 0 | Cùng tổng raw mỗi lượt, chia nhiều hit để đo Block và Weak theo hit |
| Three-target AoE | 5 | A 325 / 2, B 27 / 0, C 36 / 3 | AoE, Block từng mục tiêu và intent bị loại khi mục tiêu chết |

Tất cả địch giả định có lịch đánh cố định và không dùng mechanic encounter. A trong Three-target được đặt HP cao để giữ mục tiêu chuẩn khi so các kế hoạch đánh đơn. Xem [scenario JSON](scenarios/) để đọc từng intent và điều kiện dừng.

## Một số kết quả thực tế

Scaling, Mid, Ordinary, cùng kịch bản 10 lượt. Tất cả bốn replay quan sát đủ 10 lượt.

| Deck | Damage T1 | T3 | T5 | T10 | Block tạo | Effective Block | HP mất / hồi | Energy setup |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Strength | 27 | 64 | 126 | 225 | 69 | 40 | 11 / 0 | 1 |
| Exhaust | 17 | 53 | 75 | 196 | 101 | 45 | 12 / 0 | 1 |
| HP Loss | 44 | 93 | 142 | 450 | 118 | 47 | 32 / 6 | 1 |
| Block Scaling | 16 | 49 | 74 | 116 | 164 | 57 | 10 / 0 | 0 |

- **Strength Late, Scaling.** Favorable đầu tư cả T1 vào Demon Form, gây 0 damage T1, 268 tích lũy T5 và thắng T7. Ordinary gây 30 T1, đạt 147 ở T5 và thắng T9. Unfavorable thắng T9 nhưng đạt 163 ở T5, cho thấy nhãn draw đầu trận không bảo đảm thứ tự sức mạnh ở mọi mốc.
- **HP Loss Mid, Frontload.** Cả hai line cùng draw Favorable thắng T1, gây 52 damage vào HP địch. Package-balanced dùng Rupture và Bloodletting, tự mất 5 HP, trong khi Preserve HP tự mất 2 HP và dành 0 Energy cho setup. Burning Blood hồi vừa đủ cả hai. Lợi ích setup phụ thuộc vào việc trận còn kéo dài.
- **Block Late, Heavy-hit.** Cùng draw Favorable, Defense First chịu 27 HP mất và gây 86 damage trong 5 lượt, so với 36 HP mất và 83 damage ở line gốc. Đến T3 line phòng thủ mới có 31 damage so với 46 ở line gốc. Đây là kết quả của deck high-roll trong profile này.
- **Exhaust Mid, Scaling Ordinary.** Feel No Pain và lựa chọn Exhaust tạo 101 Block, với 45 Block thực dùng. Cùng replay có 196 damage. Mức Block tạo và mức phòng thủ thực dùng được lưu riêng để thấy rủi ro đầu tư Block ở lượt ít áp lực.

## Ngoài phạm vi pilot

| Hạng mục | Trạng thái |
| --- | --- |
| Deck phổ biến, win rate, draw distribution, điều kiện Ascension và run economy | UNKNOWN |
| Đối chiếu combat log hoặc playtest trong engine | UNKNOWN |
| Encounter thật, hành vi quái động, phần thưởng, potions và multiplayer | UNSUPPORTED |
| Ironclad ngoài 24 card đã đăng ký, relic bổ sung, địch gây debuff hoặc có phase, card generation, Retain, Sly, Ethereal, và cost động | UNSUPPORTED |
| Bốn nhân vật vanilla còn lại | Chờ review pilot |

[Dashboard](ironclad-benchmark.html) · [JSON tổng hợp](ironclad-benchmark.json)

