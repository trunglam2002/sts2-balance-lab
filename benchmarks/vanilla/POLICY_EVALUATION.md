# Đánh giá policy · Phase 7

Scope gồm năm nhân vật Vanilla Solo v0.111.1, Steam build 26655341. Phép so sánh dùng 20 deck Mid × 5 scenario × 10 seed ở 80/80 HP. Phân tích code và trọng số là **ESTIMATED**. So sánh từ replay là **CALCULATED**. Chất lượng chơi so với expert và đối chiếu combat engine là **UNKNOWN**.

## Policy đối chứng

| Phạm vi | Nguồn sai lệch và chuỗi cần kiểm tra |
| --- | --- |
| Chung | `vanilla_library.score` thưởng core và card 0 Energy, cộng hit/draw/Block riêng từng lá. Điểm Block dựa trên tổng intent cơ bản, trước Weak/Osty/lethal. Thứ tự tùy hand khi bằng điểm. Priority cố định có thể tiêu Energy cho Block trước lethal hoặc chơi Power sát cuối trận. |
| Ironclad | Fixture cũ dùng hành động tác giả soạn. Greedy đối chứng mới dùng cùng dạng điểm local: đánh giá lượng Block, damage cơ bản, draw, Power và giá HP. Nó có thể dùng Twin Strike trước Inflame, Body Slam trước Taunt, Bloodletting thiếu payoff hoặc Burning Pact tiêu nhầm tài nguyên. Fixture tác giả soạn giữ riêng. |
| Silent | `policy_score` ưu tiên Sly nếu có lá discard, nhưng phụ thuộc điểm từng lá và mục tiêu được chọn sau draw. Poison dựa trên horizon toàn trận; Accuracy, Shiv và Speedster có thể được đầu tư sai lúc. Memento Mori dùng số discard hiện tại, gây nguy cơ đánh sớm. |
| Defect | `policy_score` đánh giá Dualcast theo orb đầu và Focus hiện tại. Ưu tiên này có thể evoke trước Defragment, ghi nhận giá trị thấp cho việc cycle orb có lead-up, hoặc trả Energy để tăng slot và trì hoãn overflow sắp có lợi. Hologram và All for One cần discard đã có mục tiêu giá trị. |
| Regent | `policy_score` dùng ngưỡng Forge và Stars. Chọn Blade ở ngưỡng có thể bỏ qua Forge chơi được ngay. Kiểm tra Skill còn lại của Lunar Blast chưa so tổng Energy và giá trị chuỗi. Falling Star, Astral Pulse và Comet cạnh tranh cùng Stars. Creation trigger có giá trị cao hơn sau Arsenal hoặc Pillar. |
| Necrobinder | `policy_score` dùng HP Osty và incoming thô để chấm Sacrifice. Thứ tự Summon, Osty hit và Sacrifice có thể đổi cả offense lẫn defense. Doom dựa trên bonus cố định dù payoff phụ thuộc threshold và khả năng sống qua enemy turn. Soul Storm và Pull From Below hưởng lợi khi resource đã tăng trước hit. |

## Search và tiêu chí so sánh

Search mở rộng chuỗi tối đa ba bước, giữ ba nhánh mỗi độ sâu và chạy tối đa 30 mô phỏng action cho mỗi quyết định. Nó xét từng mục tiêu sống, gộp các bản sao card giống nhau, cho phép dừng và dùng evaluator hiện tại để chiếu đến cuối lượt. Victory có ưu tiên cao, sau đó utility dùng HP địch mất, HP người chơi còn lại, chi phí tự mất HP và giá trị setup theo runway ước tính. Một action được thực thi rồi search lại. Energy chỉ được dùng khi utility tăng. Sly, Exhaust và retrieval dùng lựa chọn theo heuristic trên card thấy được.

Một projection chỉ dùng số lá có thể rút. Khi nhánh sắp rút bài, đánh giá cơ hội từ Energy còn lại và áp trigger có lượng xác định như Speedster. Danh tính bài mới chỉ xuất hiện khi action thật chạy. Các quyết định ngẫu nhiên trong mô phỏng dùng ứng viên đại diện xác định. RNG thật được dùng bởi compiler khi lập trace, rồi verifier chạy lại chuỗi đó. Cùng seed cố định opening shuffle và seed stream cho các quyết định ngẫu nhiên/reshuffle; khác action có thể làm hai stream tiêu thụ khác nhau.

Cùng search budget và utility áp dụng trên cả năm nhân vật. Khả năng nhìn hết payoff khác nhau theo archetype. Search đo trực tiếp combo ngắn như Strength/Attack, Forge/Blade, Stars/Comet, Focus/Evoke, Summon/Osty và lethal Doom. Search dừng ở draw nên có thông tin ít hơn với Draw/Burst, Discard/Sly và Soul. Orb ngẫu nhiên trên nhiều mục tiêu dùng một dự phóng đại diện. Combo dài, Retain và tích tài nguyên qua nhiều lượt phụ thuộc nhiều hơn vào heuristic runway.

Mỗi cặp đánh giá kết thúc (victory, horizon, defeat), kill turn khi cả hai thắng, tổng actual HP damage cộng HP executed bởi Doom, và net HP lost. Pareto thắng nghĩa là một policy có ít nhất một trục tốt hơn và không tệ hơn ở các trục còn lại. Effective Block, Energy dư, setup và self-loss được theo dõi riêng. Mẫu đếm theo seed-deck-scenario, không suy luận thống kê trên người chơi.

## Kết quả ghép cặp

Mỗi dòng có 200 cặp. Δ là median của hiệu search trừ greedy trên từng cặp. Δ HP mất ròng dương nghĩa là mất thêm HP.

| Character | Search tốt hơn | Greedy tốt hơn | Mixed | Tie | Victory greedy → search | Δ actual HP damage | Δ Effective Block | Δ HP mất ròng |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| Ironclad | 57 | 26 | 107 | 10 | 30 → 44 | +14.5 | −6 | +3 |
| Silent | 44 | 51 | 94 | 11 | 18 → 19 | 0 | 0 | 0 |
| Defect | 60 | 41 | 87 | 12 | 37 → 34 | 0 | 0 | 0 |
| Regent | 79 | 21 | 76 | 24 | 25 → 38 | +9 | 0 | 0 |
| Necrobinder | 36 | 68 | 78 | 18 | 29 → 31 | −2.5 | −1 | 0 |
| Tổng | 276 | 207 | 442 | 75 | 139 → 166 | | | |

- **Ironclad Strength, frontload, seed 7106.** Greedy mở với Uppercut và Strike, đạt 50 damage ở T3. Search mở Thunderclap rồi Uppercut, sau đó Twin Strike và Strike ở T2 để giết địch. Cả hai mất ròng 0 HP. Trên heavy-hit và multi-hit nói chung, median HP mất ròng tăng 7 với search.
- **Regent Forge, heavy-hit, seed 7107.** Search dùng Falling Star → Wrought in War → Sovereign Blade ngay T1. Cả trận search đạt 116 damage và mất 30 HP, greedy đạt 57 damage và mất 25 HP. Đây là một trade-off offense/defense. Trên toàn bộ Regent, search có thêm 13 victory.
- **Silent Draw/Burst, scaling, seed 7107.** Cả hai setup Speedster T1. Greedy chơi Backflip trước Predator ở T2 và tiếp tục lặp được draw/payoff. Search ghi 156 damage và mất ròng 1 HP, greedy ghi 189 và mất ròng 3. Trên three-target, median damage search giảm 7.5.
- **Defect Orb/Focus, three-target, seed 7101.** Greedy chơi Sweep → Defragment → Dualcast ở T1. Search đánh đổi setup Focus sớm để giảm HP mất xuống 13 từ 28, với damage giảm xuống 101 từ 148. Cả character mất ba victory so với greedy; ở three-target có 13 cặp greedy vượt và 5 cặp search vượt.
- **Necrobinder Osty/Summon, scaling, seed 7107.** Search ưu tiên Summon trước Unleash T1 và dùng Spur ít hơn trong cả trận. Greedy đạt 329 damage, search đạt 271, cùng mất ròng 0 HP. Trong scaling, greedy vượt 30/40 cặp và median actual HP damage của search giảm 47. Search vẫn có hiệu quả cho một số frontload và test lethal Doom.

Search là policy bổ sung. Giữ greedy Phase 6 làm đối chứng cho Silent, Defect, Regent và Necrobinder; dùng greedy đối chứng mới và fixture tác giả soạn cho Ironclad. Tier B/C dùng chung search để khảo sát, với bất lợi đã đo của từng archetype. Tách các profile khi so sánh custom, đặc biệt các phép đo scaling với Necrobinder, draw dài với Silent và nhiều mục tiêu với Defect. Các bảng scenario chi tiết và trace nằm ở [JSON benchmark](vanilla-benchmark.json) và bundle từng nhân vật.
