# Validation report · Vanilla Solo v0.111.1

Đối chiếu snapshot [manifest](../../data/manifest.json) và assembly Steam build 26655341. File `data_sts2_windows_x86_64/sts2.dll` có SHA-256 `3FB1FA1BF0249087B706A5D0F062A60579E2F5B08DF4EE477DDD6F2607F654D5`, trùng Phase 5. Dùng ILSpy CLI 9.1 để đọc logic trực tiếp từ DLL này. Các tên lớp bên dưới thuộc `MegaCrit.Sts2.Core`. Tham số card và upgrade được đối chiếu với từng pool [Silent](../../data/vanilla/silent/cards.json), [Defect](../../data/vanilla/defect/cards.json), [Regent](../../data/vanilla/regent/cards.json), [Necrobinder](../../data/vanilla/necrobinder/cards.json) và [token](../../data/shared/other_cards.json).

## Bằng chứng và kiểm thử handler

| Nhân vật | Nhóm cơ chế | Logic local · VERIFIED | Kiểm tra Python |
| --- | --- | --- | --- |
| Silent | Poison | `PoisonPower.AfterSideTurnStart` dùng damage unpowered/unblockable rồi giảm stack nếu target sống. `NoxiousFumesPower.AfterSideTurnStart` áp Poison đầu phe player. | Poison xuyên Block, tick trước intent, giảm stack, Fumes xuất hiện ở lượt sau. |
| Silent | Shiv | `BladeDance.OnPlay`, `CloakAndDagger.OnPlay`, `Shiv.CreateInHand`, `Shiv.OnPlay` và `AccuracyPower`. | Ba instance độc lập, Accuracy base cho 24 damage qua ba Shiv, kiểm Exhaust. |
| Silent | Discard và Sly | `Prepared.OnPlay` rút trước khi chọn. `CardCmd.DiscardAndDraw` ghi toàn bộ batch discard trước các Sly autoplay. `CardCmd.AutoPlay` dùng lại instance ở pile hiện tại, kể cả khi một lần autoplay trước đã rút nó. `MementoMori` đọc history discard trong lượt. | Kiểm hai discard của Prepared+, Reflex xáo/rút trong batch, Tactician thêm Energy và Memento Mori tính đúng số discard. |
| Silent | Draw và relic | `RingOfTheSnake.ModifyHandDraw` thêm 2 lá lượt 1. `SpeedsterPower.AfterCardDrawn` yêu cầu `!fromHandDraw`. `Predator.OnPlay` áp `DrawCardsNextTurnPower`. | Opening 7 lá, Backflip kích Speedster, hand draw thông thường không kích, Predator thêm 2 lá lượt sau. |
| Defect | Orb slots, Channel và Evoke | `Defect.BaseOrbSlotCount`, `CrackedCore.BeforeSideTurnStart`, `OrbQueue.TryEnqueue`, `OrbCmd.Channel/EvokeNext`, `Dualcast.OnPlay`. | Khởi đầu 3 slot và 1 Lightning. Overflow bỏ orb đầu trước khi thêm orb mới. Dualcast kích hai lần và lấy ra một lần, Capacitor tăng slot. |
| Defect | Focus và passive | `FocusPower.ModifyOrbValue`, `LightningOrb`, `FrostOrb`, `PlasmaOrb`, `CombatManager.DoTurnEnd`. | Lightning/Frost cộng Focus. Frost tạo Block trước enemy hit. Plasma cấp Energy sau refresh và độc lập với Focus. |
| Defect | Recursion và Claw | `Hologram.OnPlay` chọn instance trong discard. `AllForOne.OnPlay` lọc card cost 0. `Claw.OnPlay` tăng Claw sau hit. | Cùng instance quay lại hand, Hologram+ không Exhaust, nhiều Claw cùng scale sau các hit. |
| Defect | Energy và Power | `SubroutinePower.BeforeCardPlayed/AfterCardPlayed` lưu Power active trước play rồi hoàn Energy theo snapshot. `EnergyNextTurnPower.AfterEnergyReset` xử lý nguồn trễ. | Subroutine không tự hoàn Energy khi stack chưa có. Power kế tiếp cấp Energy, Plasma và Energy trễ vào đúng lượt. |
| Regent | Stars | `DivineRight.AfterRoomEntered`, `PlayerCmd.GainStars/LoseStars`, `FallingStar.OnPlay`, `SolarStrike.OnPlay`, `GatherLight.OnPlay`. | Bắt đầu với 3 Stars, trả Stars trước hit, từ chối chi vượt budget, đối soát đầu/cuối từng lượt. |
| Regent | Forge và Blade | `ForgeCmd.Forge` tạo Blade khi cần rồi tăng damage. `SovereignBlade` có base damage 10, giá 2 Energy và Retain. `FurnacePower.AfterSideTurnStart` kích Forge. | Một Blade, Retain cuối lượt, damage tích Forge, Furnace tạo Blade trước lần Forge tiếp theo. |
| Regent | Skill-chain | `LunarBlast.OnPlay` đếm Skill đã hoàn tất. `MakeItSo.AfterCardPlayedLate` đưa chính instance về hand mỗi ba Skill. | Ba Skill hồi Make It So từ draw, Lunar Blast base đánh ba hit. |
| Regent | Created cards | `CollisionCourse.OnPlay`, `CardPileCmd.AddGeneratedCardsToCombat`, `ArsenalPower`, `PillarOfCreationPower`, `Supermassive`. | Tạo riêng từng instance, hand đầy chuyển sang discard, Strength sau khi tạo Blade và Pillar tạo Block cho mỗi card. |
| Necrobinder | Osty, Summon, Sacrifice | `BoundPhylactery.BeforeCombatStart/AfterEnergyResetLate`, `OstyCmd.Summon`, `CreatureCmd.GainMaxHp`, `DieForYouPower.ModifyUnblockedDamageTarget`, `Sacrifice.OnPlay`. | Summon cộng cả HP và Max HP khi sống. Revive đặt lại Max HP. Block hấp thụ trước khi Osty nhận hit và phần tràn tới player. Osty chết trước lúc Sacrifice tạo Block. Spur hồi sau khi Summon. |
| Necrobinder | Doom | `DoomPower.BeforeSideTurnEnd` kích trên phe enemy sau intent, theo ngưỡng `CurrentHp <= Amount`. `ShroudPower.AfterPowerAmountChanged` tạo Block khi apply. | Địch còn thực hiện intent trước khi bị Doom kết liễu, HP thực thi ghi riêng, defeat chặn kết liễu. |
| Necrobinder | Soul | `Reave.OnPlay` nâng cấp Soul khi Reave+. `CardPileCmd` chèn vào draw tại vị trí RNG. `Soul.OnPlay`, `DevourLifePower.AfterCardPlayed` và `SoulStorm`. | Soul+ rút 3, Summon qua Devour Life, Soul vào Exhaust và được Soul Storm tính. |
| Necrobinder | Ethereal | `CombatManager.DoTurnEnd`, `SpiritOfAshPower.AfterCardPlayed` và `PullFromBelow.OnPlay`. | Lá chưa chơi đi Exhaust. Lá đã chơi được tính cho Block và số hit. Hai trường hợp giữ ledger riêng. |

Phase 6 dùng cùng quy tắc integer damage và damage cap của Phase 5 cho fixture. Từng hit giới hạn theo Block, HP, mục tiêu còn sống. Verifier kiểm số instance trên mọi zone sau mỗi event, giới hạn tay 10, Energy và Stars, lựa chọn còn hợp lệ, hoán vị discard và dừng sau lethal hoặc horizon. Negative tests cũng kiểm Tier B bị từ chối và mục tiêu RNG sai. Xem [tests](../../tests/test_vanilla_replay.py) và [kiểm chứng Phase 5](ironclad/VALIDATION_REPORT.md).

## Kết quả

- 51 test đạt, gồm 29 test hiện có, 20 test cơ chế Phase 6 và hai test replay từ artifact trên đĩa.
- 720 replay mới được xác minh từ input explicit. 182 replay Ironclad cũ được đối chiếu toàn bộ snapshot và result trên đĩa.
- JavaScript dashboard qua mô phỏng DOM cho 45 tổ hợp stage/scenario/draw, lọc năm nhân vật và archetype, chọn nhiều archetype và trạng thái Tier B/C. Chrome headless không xuất DOM trong môi trường hiện tại. Kiểm tra hiển thị trực tiếp trong trình duyệt còn **UNKNOWN**.
- Xem [coverage](BENCHMARK_COVERAGE.md) và [giới hạn](KNOWN_LIMITATIONS.md) để phân biệt kết quả **CALCULATED** với phần **UNSUPPORTED**.

## Phase 7 · Validation

Vanilla Solo v0.111.1, Steam build 26655341. Lệnh dựng report là `python -B scripts/vanilla_calibration.py`. Lệnh regression là `python -B -m unittest discover -s tests -v`. Kết quả **CALCULATED** gồm 63 test pass, bao gồm đọc lại toàn bộ 902 fixture từ disk và so kết quả Phase 5/6 đã lưu. Test tier ngoài phạm vi đổi từ B sang D vì B là đầu vào được hỗ trợ ở Phase 7.

Các test mới kiểm tra lethal trước Block, Strength/Vulnerable trước Attack, Stars/Forge, Focus/Evoke, Summon/Osty, Doom sau hit, self-loss, thứ tự relic T1 và refresh, draw order ẩn, RNG mở đầu ghép cặp, overkill, hồi HP và missing quantile. Mỗi replay seeded biên dịch một trace và được tính lại độc lập bằng verifier. Bundle giữ draw order, reshuffle, quyết định và action để tái kiểm tra.

Nguồn relic và upgrade lấy từ snapshot pinned trong `data/shared/relics.json` và `data/vanilla/*/cards.json`. Hành vi được thực thi là **CALCULATED** theo model. Cài đặt game và log cục bộ có dấu vết v0.111.1, nhưng log đọc được đến từ môi trường có mod và chưa có đủ chuỗi vanilla khớp một fixture tổng hợp gồm trạng thái đầu, thứ tự rút, RNG và outcome từng action. Engine runtime validation giữ **UNKNOWN**; hiệu ứng ngoài catalog giữ **UNSUPPORTED**.

Ki?m tra artifact x?c nh?n 120 deck, 900 group, 6.200 m?u seeded, 902 ???ng d?n fixture v? opening order gi?ng nhau trong 1.000 c?p. Smoke test JavaScript ch?y lu?ng seeded, Tier C v?i HP g?c, b? l?c percentile v? ?? th? fixture Early trong DOM gi? l?p.
