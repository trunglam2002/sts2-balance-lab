# Defense Benchmark

> Bản tái dựng từ báo cáo Deep Research đã lưu; không phải bản sao file con gốc. Snapshot v0.111.1, build 26655341, Vanilla Solo. Không có playtest.

Mình đã tạo static power-budget theo rarity/cost từ toàn bộ cardpool. Đây chỉ là baseline cho những card có `damage` hoặc `block` số trực tiếp; nó **không định giá Poison, Doom, Orb, Forge, Stars, draw, Exhaust hoặc multiplier**. Chính vì vậy median damage/E của Rare đôi khi thấp hơn Common/Uncommon: nhiều Rare mua một engine chứ không mua raw damage.

Một số exact benchmark có thể tính trực tiếp mà không cần đoán trigger:

| Sequence | Kết quả xác minh được |
|---|---|
| Ironclad: Rupture active → Bloodletting → Spite | Bloodletting làm mất HP → +1 Strength; Spite hit 2 lần, tổng 12 damage trước modifier địch |
| Ironclad: Feel No Pain active → Second Wind exhaust 3 non-Attacks | 15 Block từ Second Wind + 9 Block từ Feel No Pain = **24 Block**, đổi bằng 3 card bị Exhaust |
| Silent: Accuracy active → Blade Dance → 3 Shivs | 3 × (4 base + 4 Accuracy) = **24 damage** |
| Defect: All for One → Claw + Go for the Eyes từ Discard | 10 + 3 + 3 = **16 immediate damage**, cộng Weak nếu intent hợp lệ |
| Regent: Decisions, Decisions → Refine Blade ×3 | **Forge +24**; không giả định stacking Energy-next-turn nếu chưa có execution logic |
| Necrobinder: Sacrifice với Osty Max HP 20 | **60 Block**, nhưng Osty chết |

Đây chính là kiểu benchmark hữu ích cho custom balance: không chỉ ghi “24 Block/1E”, mà phải giữ cả **setup cost và tài sản đã mất**. Ironclad có thể đạt Block/E cực cao qua Feel No Pain + Second Wind, nhưng cần Power setup và phá hủy hand. Necrobinder có thể tạo 60 Block với Sacrifice, nhưng đổi bằng Osty. Vì vậy lấy những con số peak này làm baseline raw card sẽ dẫn tới buff quá mức.

Về relic, vanilla cũng giữ nguyên logic đó. Ironclad relics thưởng HP-loss/Strength/Exhaust; Silent thưởng Shiv/discard/Poison; Defect thưởng Orb/0-cost; Regent thưởng Stars/Forge/card creation; Necrobinder thưởng Osty/Doom/Soul/Ethereal. Các multiplier mạnh thường có trigger hẹp: Gold-Plated Cables chỉ tác động rightmost Orb; Helical Dart cần Shiv; Vitruvian Minion chỉ áp dụng card có “Minion”; Undying Sigil chỉ hoạt động khi Doom đã đạt threshold. Dữ liệu public của Spire Codex thể hiện rõ các relic chuyên biệt này. [Nguồn 1](https://github.com/ptrlrd/spire-codex/blob/main/data/eng/relics.json)

Framework cuối cùng dùng mô hình **Power–Cost–Risk**, thay vì chỉ so damage/E. Power gồm frontload, sustained damage, burst, defense, AoE, draw, Energy, sustain và consistency. Cost gồm Energy, HP, resource, card slot, setup turn. Risk gồm bad draw, counterplay, dead-card, overcommit và mất tài sản.

Đối với mỗi archetype custom, mình đề xuất chấm 0–5 trên 10 trục sức mạnh và 5 trục “tax”, rồi tính ba biến:

**Breadth** = số power axis đạt ≥4.  
**Tax** = mức setup/resource/HP/deckbuilding/counterplay trung bình.  
**SelfCover** = số điểm yếu archetype có thể tự xóa bằng card/relic trong chính pool mà không phải đổi engine.

Một archetype đáng báo động khi **Breadth cao + Tax thấp + SelfCover cao** cùng lúc. Đây chính xác là cách phát hiện trường hợp một nhân vật có nhiều công cụ tốt không phải vì từng card riêng lẻ quá mạnh, mà vì mọi điểm yếu đều có giải pháp nội bộ rẻ.

Synergy lành mạnh làm cost **đáng trả hơn**, không làm cost biến mất. Rupture thưởng HP loss nhưng HP vẫn mất. Feel No Pain thưởng Exhaust nhưng card vẫn bị loại. Mirage thưởng việc tích Poison nhưng cần Poison trước. Sacrifice trả Block cực lớn nhưng mất Osty. Ngược lại, nếu custom resource generator vừa phòng thủ tốt, resource được giữ lại còn tăng damage, spender hoàn resource, rồi draw/Energy cũng scale theo resource đó, thì vòng lặp đã xóa gần hết trade-off.

Mình đã tạo schema benchmark cho **turn 1–10, cumulative T3/T5/T10, bad draw, single-target và AoE** cho toàn bộ archetype, nhưng những trường chưa thể chứng minh được được để `requires simulator` thay vì điền số đoán. Đây là lựa chọn có chủ ý: patch v0.111.1 từng phải sửa các interaction auto-play/trigger/infinite, chứng minh card text không đủ để tái tạo engine chính xác trong mọi trường hợp. [Nguồn 1](https://slaythespire.wiki.gg/wiki/Slay_the_Spire_2%3AV0.111.1_-_Major_Update_3) [Nguồn 2](https://steamdb.info/patchnotes/26655341/)

Khi có combat simulator, benchmark nên chạy nhiều permutation/shuffle thay vì một “hand đẹp”: lấy median, P10 và P90 của damage, Block, HP loss, Energy waste và kill turn. Tách ba enemy profile: single-hit, multi-hit và 3-target AoE. Peak “reasonable” phải tách khỏi perfect high-roll. Điều này tránh lỗi phổ biến là nerf một archetype chỉ vì có một combo lý thuyết 1.000 damage nhưng acquisition/setup gần như không xảy ra.
