# Setup and Scaling

> Bản tái dựng từ báo cáo Deep Research đã lưu; không phải bản sao file con gốc. Snapshot v0.111.1, build 26655341, Vanilla Solo. Không có playtest.

Vanilla cho thấy một pattern rất nhất quán: **resource mạnh phải có opportunity cost**. HP của Ironclad tạo Energy và Strength nhưng HP vẫn mất; Exhaust tạo Block/draw/damage nhưng card vẫn biến khỏi vòng rút; Silent discard cho selection và trigger nhưng cần đủ hand density; Defect Orb cần slots/Focus/channel sequencing; Regent Stars là currency tiêu được còn Forge là sức mạnh tích lũy; Necrobinder Osty có thể trở thành damage hoặc Block nhưng Sacrifice thực sự giết summon asset.

Đặc biệt, một resource không nên đồng thời làm quá tốt cả năm việc: tạo defense trong lúc tích, tăng offense khi giữ, hoàn lại khi tiêu, tạo draw/Energy, và không có cap/diminishing return. Vanilla có thể cho từng mảnh riêng lẻ, nhưng thường yêu cầu Rare, relic, setup hoặc trade-off để nối chúng lại. Đây là tiêu chí hữu ích nhất để phát hiện custom character “quá toàn diện”.

Setup cũng có giá thật. Demon Form/Barricade/Echo Form là những card Power đắt và có thể gần như chiếm cả turn; Poison có tốc độ payoff chậm; Forge cần Sovereign Blade package; Doom cần threshold. Một scaling card không mất cân bằng chỉ vì uncapped: vấn đề xảy ra khi **chính quá trình setup cũng cung cấp đủ damage, defense, draw và Energy để setup không còn là một sự hy sinh**.

Mình đã tạo schema benchmark cho **turn 1–10, cumulative T3/T5/T10, bad draw, single-target và AoE** cho toàn bộ archetype, nhưng những trường chưa thể chứng minh được được để `requires simulator` thay vì điền số đoán. Đây là lựa chọn có chủ ý: patch v0.111.1 từng phải sửa các interaction auto-play/trigger/infinite, chứng minh card text không đủ để tái tạo engine chính xác trong mọi trường hợp. [Nguồn 1](https://slaythespire.wiki.gg/wiki/Slay_the_Spire_2%3AV0.111.1_-_Major_Update_3) [Nguồn 2](https://steamdb.info/patchnotes/26655341/)

Khi có combat simulator, benchmark nên chạy nhiều permutation/shuffle thay vì một “hand đẹp”: lấy median, P10 và P90 của damage, Block, HP loss, Energy waste và kill turn. Tách ba enemy profile: single-hit, multi-hit và 3-target AoE. Peak “reasonable” phải tách khỏi perfect high-roll. Điều này tránh lỗi phổ biến là nerf một archetype chỉ vì có một combo lý thuyết 1.000 damage nhưng acquisition/setup gần như không xảy ra.
