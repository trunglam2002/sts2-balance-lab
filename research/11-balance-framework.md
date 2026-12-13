# Balance Framework

> Bản tái dựng từ báo cáo Deep Research đã lưu; không phải bản sao file con gốc. Snapshot v0.111.1, build 26655341, Vanilla Solo. Không có playtest.

Kết quả nổi bật nhất là năm nhân vật vanilla **không cân bằng bằng cách có cùng damage/block**, mà bằng cách đặt những loại “thuế” khác nhau lên sức mạnh. Ironclad trả HP, Exhaust hoặc tempo Power; Silent trả consistency/hand sequencing hoặc delay của Poison; Defect trả setup time cho Orbs/Focus; Regent trả tài nguyên Stars và thời gian tích Forge; Necrobinder quản lý Osty, Doom, Soul và Ethereal như nhiều tài sản không thể thay thế hoàn toàn cho nhau. Điều này phù hợp với cách game phân biệt hệ cơ chế riêng của từng nhân vật thay vì dùng một resource chung. [Nguồn 1](https://github.com/ptrlrd/spire-codex/blob/main/data/guides.json) [Nguồn 2](https://github.com/ptrlrd/spire-codex/blob/main/data/guides/characters-guide.md)

| Nhân vật | Các archetype chính xác định từ snapshot | Trade-off trung tâm |
|---|---|---|
| Ironclad | HP-loss/Rupture; Exhaust; Block conversion; Strength/attack-chain | HP, Exhausted cards, Power setup |
| Silent | Discard/Sly; Shiv; Poison; Draw/burst setup | sequencing, delayed damage, hand commitment |
| Defect | Orb/Focus; 0-cost recursion; Plasma/Energy; Power scaling | setup, slot pressure, delayed payoff |
| Regent | Stars economy; Forge/Sovereign Blade; Skill-chain; Created-card engine | resource timing, sequencing, deferred payoff |
| Necrobinder | Osty/Summon; Doom; Soul; Ethereal | asset sacrifice, threshold timing, deck pollution/setup |

Các archetype này không phải những “hộp kín”. Vanilla thường cho các enabler có **floor value độc lập**: card vẫn hữu ích trước khi đủ combo, rồi mới tăng mạnh khi engine hình thành. Community-data guide của Spire Codex cũng quan sát thấy các package chồng lấn tương tự: Ironclad HP-loss + Exhaust, Silent discard + Shiv, Defect 0-cost + Orb, Regent skill-chain, Necrobinder Soul/Osty/Doom. Tuy nhiên guide đó được dùng làm cross-check định tính, còn benchmark chính vẫn khóa theo snapshot v0.111.1. [Nguồn 1](https://github.com/ptrlrd/spire-codex/blob/main/data/guides/builds-guide.md)

Điều này dẫn tới một quy tắc thiết kế quan trọng: **một archetype vanilla mạnh thường có Rare/relic nâng ceiling, nhưng không cần Rare duy nhất để tồn tại**. Exhaust có các enabler thấp rarity trước Dark Embrace; Shiv có Blade Dance trước các multiplier lớn; Defect có Ball Lightning/Cold Snap trước Focus/slot scaling; Regent có Refine Blade/Wrought in War trước The Smith; Necrobinder có Scourge trước Reaper Form. Đây là một benchmark tốt hơn nhiều so với “mỗi Common phải gây X damage”.

Vanilla cho thấy một pattern rất nhất quán: **resource mạnh phải có opportunity cost**. HP của Ironclad tạo Energy và Strength nhưng HP vẫn mất; Exhaust tạo Block/draw/damage nhưng card vẫn biến khỏi vòng rút; Silent discard cho selection và trigger nhưng cần đủ hand density; Defect Orb cần slots/Focus/channel sequencing; Regent Stars là currency tiêu được còn Forge là sức mạnh tích lũy; Necrobinder Osty có thể trở thành damage hoặc Block nhưng Sacrifice thực sự giết summon asset.

Đặc biệt, một resource không nên đồng thời làm quá tốt cả năm việc: tạo defense trong lúc tích, tăng offense khi giữ, hoàn lại khi tiêu, tạo draw/Energy, và không có cap/diminishing return. Vanilla có thể cho từng mảnh riêng lẻ, nhưng thường yêu cầu Rare, relic, setup hoặc trade-off để nối chúng lại. Đây là tiêu chí hữu ích nhất để phát hiện custom character “quá toàn diện”.

Setup cũng có giá thật. Demon Form/Barricade/Echo Form là những card Power đắt và có thể gần như chiếm cả turn; Poison có tốc độ payoff chậm; Forge cần Sovereign Blade package; Doom cần threshold. Một scaling card không mất cân bằng chỉ vì uncapped: vấn đề xảy ra khi **chính quá trình setup cũng cung cấp đủ damage, defense, draw và Energy để setup không còn là một sự hy sinh**.

Framework cuối cùng dùng mô hình **Power–Cost–Risk**, thay vì chỉ so damage/E. Power gồm frontload, sustained damage, burst, defense, AoE, draw, Energy, sustain và consistency. Cost gồm Energy, HP, resource, card slot, setup turn. Risk gồm bad draw, counterplay, dead-card, overcommit và mất tài sản.

Đối với mỗi archetype custom, mình đề xuất chấm 0–5 trên 10 trục sức mạnh và 5 trục “tax”, rồi tính ba biến:

**Breadth** = số power axis đạt ≥4.  
**Tax** = mức setup/resource/HP/deckbuilding/counterplay trung bình.  
**SelfCover** = số điểm yếu archetype có thể tự xóa bằng card/relic trong chính pool mà không phải đổi engine.

Một archetype đáng báo động khi **Breadth cao + Tax thấp + SelfCover cao** cùng lúc. Đây chính xác là cách phát hiện trường hợp một nhân vật có nhiều công cụ tốt không phải vì từng card riêng lẻ quá mạnh, mà vì mọi điểm yếu đều có giải pháp nội bộ rẻ.

Synergy lành mạnh làm cost **đáng trả hơn**, không làm cost biến mất. Rupture thưởng HP loss nhưng HP vẫn mất. Feel No Pain thưởng Exhaust nhưng card vẫn bị loại. Mirage thưởng việc tích Poison nhưng cần Poison trước. Sacrifice trả Block cực lớn nhưng mất Osty. Ngược lại, nếu custom resource generator vừa phòng thủ tốt, resource được giữ lại còn tăng damage, spender hoàn resource, rồi draw/Energy cũng scale theo resource đó, thì vòng lặp đã xóa gần hết trade-off.

Mình đã tạo schema benchmark cho **turn 1–10, cumulative T3/T5/T10, bad draw, single-target và AoE** cho toàn bộ archetype, nhưng những trường chưa thể chứng minh được được để `requires simulator` thay vì điền số đoán. Đây là lựa chọn có chủ ý: patch v0.111.1 từng phải sửa các interaction auto-play/trigger/infinite, chứng minh card text không đủ để tái tạo engine chính xác trong mọi trường hợp. [Nguồn 1](https://slaythespire.wiki.gg/wiki/Slay_the_Spire_2%3AV0.111.1_-_Major_Update_3) [Nguồn 2](https://steamdb.info/patchnotes/26655341/)

Khi có combat simulator, benchmark nên chạy nhiều permutation/shuffle thay vì một “hand đẹp”: lấy median, P10 và P90 của damage, Block, HP loss, Energy waste và kill turn. Tách ba enemy profile: single-hit, multi-hit và 3-target AoE. Peak “reasonable” phải tách khỏi perfect high-roll. Điều này tránh lỗi phổ biến là nerf một archetype chỉ vì có một combo lý thuyết 1.000 damage nhưng acquisition/setup gần như không xảy ra.
