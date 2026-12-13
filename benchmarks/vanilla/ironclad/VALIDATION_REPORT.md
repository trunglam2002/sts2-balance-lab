# Validation report · Ironclad v0.111.1

Pilot chạy trên Python 3.15 với snapshot Vanilla Solo và bản Steam local khai báo build 26655341. Assembly đối chiếu là `data_sts2_windows_x86_64/sts2.dll`, SHA-256 `3FB1FA1BF0249087B706A5D0F062A60579E2F5B08DF4EE477DDD6F2607F654D5`. Dùng ILSpy CLI đọc các type tương ứng. Snapshot và game local được dùng làm nguồn đọc. [Data manifest](../../../data/manifest.json) · [Card rows](../../../data/vanilla/ironclad/cards.json) · [Starter deck](../../../data/vanilla/ironclad/starter_deck.json)

## Cơ chế và bằng chứng

| Cơ chế | Logic đối chiếu trong assembly | Kiểm tra |
| --- | --- | --- |
| Strength / Weak / Vulnerable | `StrengthPower` cộng damage cho powered attack. `WeakPower` và `VulnerablePower` nhân 0.75 và 1.5. `CreatureCmd.Damage` chuyển số đã modifier tới `Creature.DamageBlockInternal` và `LoseHpInternal`. | Kiểm từng hit Twin Strike, các hit địch bị Weak, damage trước và sau Bash. Weak/Vulnerable của địch giảm sau enemy side. |
| Thứ tự attack và debuff | `Bash.OnPlay` và `Thunderclap.OnPlay` đánh trước Vulnerable. `Uppercut.OnPlay` đánh rồi Weak rồi Vulnerable. `AttackCommand.Execute` lọc target sống cho từng hit. | Bash tự gây damage base lên mục tiêu chưa Vulnerable. AoE có Block riêng, mục tiêu chết dừng nhận đòn hoặc thực hiện intent. |
| Exhaust | `CardCmd.Exhaust` chuyển zone rồi gọi `AfterCardExhausted`. `FeelNoPainPower` tạo Block trong hook. `SecondWind.OnPlay` chụp non-Attack còn trên hand và Exhaust từng lá trước khi tạo Block. `BurningPact.OnPlay` chọn, Exhaust rồi draw. | Tái lập 24 Block với 3 non-Attack và Feel No Pain base. Kiểm thứ tự các event, Ashen Strike đọc số instance Exhaust, từ chối lựa chọn ở zone khác. |
| HP Loss và Energy | `Bloodletting.OnPlay` trả HP rồi cộng Energy. `RupturePower.AfterDamageReceived` tích trigger của card đang chơi và `AfterCardPlayed` mới tăng Strength. `Spite` lấy lịch sử mất HP trong lượt. | Tái lập Bloodletting → Spite với Rupture active, 12 damage base qua 2 hit. Hemokinesis gây damage trước khi nhận Strength từ việc tự mất HP của chính nó. Enemy hit không kích Rupture. |
| Block, Power và draw | `BarricadePower.ShouldClearBlock` giữ phần Block dư. `BodySlam` lấy Block hiện tại. `DemonFormPower.AfterSideTurnStart` tăng Strength, sau bước chuẩn bị draw trong `CombatManager` ở phạm vi đồng bộ của các fixture. `CardPileCmd.Draw` xử lý hand cap và reshuffle. `CardModel.GetResultLocationForCardPlay` đưa Power đã chơi ra khỏi combat piles. | Kiểm Block reset hoặc giữ, Block còn lại chuyển thành damage, Power rời vòng rút, hand cap 10 và không draw lại card vẫn đang xử lý. |
| Lethal và relic | `CombatManager` kết thúc khi không còn địch chính sống, hoặc mất người chơi trong Solo. `BurningBlood.AfterCombatVictory` hồi tối đa 6 HP, giới hạn Max HP. Trong scenario, mọi địch được coi là địch chính. | Bỏ qua hit thừa và intent sau thắng, cấm action ngoài lượt, test thua do enemy hit hoặc tự mất HP. Horizon không hồi. |

Hai case từ Knowledge Base được tính lại trong test với điều kiện đã khai báo. Kết quả tương ứng là 24 Block và 12 damage. Logic Rupture được kiểm bổ sung bằng Hemokinesis để phát hiện sai lệch thứ tự mà case Bloodletting → Spite không thể phân biệt. [Fixture Phase 3](../../../tests/fixtures/second-wind.json) · [Research combo](../../../research/09-combo-benchmark.md)

## Kết quả chạy

- `python -B -m unittest discover -s tests` đạt 29/29. Có 17 test cho pilot, gồm kiểm toàn bộ ma trận và kiểm âm tính cho target chết, Energy thiếu, card ngoài hand, Exhaust choice sai, instance trùng, shuffle sai, action sau lethal và sai version.
- Đọc lại và đối chiếu toàn bộ 182 cặp replay/result đã xuất bằng verifier, dùng instance và hoán vị có sẵn trong JSON. Rebuild 384 file JSON/HTML cho byte giống hệt.
- Kiểm tra JavaScript dashboard với DOM mô phỏng qua đủ 45 tổ hợp filter. Chrome và Edge headless trong môi trường này không xuất được DOM, nên hiển thị trực tiếp trong trình duyệt còn chưa được kiểm tra.
- Tổng hợp trạng thái và phát hiện theo scenario ở [BENCHMARK_COVERAGE.md](BENCHMARK_COVERAGE.md).

## Giới hạn kiểm chứng

Snapshot event được đối chiếu tĩnh với logic game và kiểm lại bằng fixture. **Độ khớp với log của engine khi chạy combat thực là UNKNOWN.** Zone cuối combat là trạng thái đóng sổ của replay trước màn thưởng hoặc dọn combat của game. Các bước dọn zone nội bộ sau defeat và victory nằm ngoài hợp đồng số liệu. Các intent, thứ tự địch A/B/C, HP, Block và vị trí draw đã viết là giả định benchmark. Handler hỗ trợ đúng các tương tác xuất hiện trong pilot và báo UNSUPPORTED đối với card hoặc cấu hình ngoài phạm vi khai báo.

Đủ điều kiện review phương pháp cho Ironclad. Coverage encounter và dữ liệu run thực vẫn cần bằng chứng trước khi dùng kết quả để so sức mạnh toàn game.

