# Game mechanics · Vanilla Solo v0.111.1

Cơ chế dưới đây dựa trên card, relic, powers, glossary và Ascension của snapshot chính. Tìm ID trong export JSON để xem mô tả gốc, template, biến và giá trị nâng cấp.

## Combat

- **Lượt và vùng card.** Glossary ghi rút 5 card ở đầu lượt. Khi Draw Pile hết, Discard Pile được xáo làm Draw Pile. Exhaust đưa card ra khỏi vòng rút tới hết combat. Ethereal tự Exhaust nếu còn trên tay cuối lượt. Retain giữ card qua cuối lượt.
- **Energy.** Năm starter kit đều có max energy 3. Card tiêu Energy theo cost và có thể có chi phí Stars riêng. Cờ X giữ quy ước của nguồn. Chi tiết mọi trường hợp dùng X và tác động của hiệu ứng giảm cost là UNKNOWN.
- **Damage và Block.** Block hấp thụ sát thương. Strength tăng attack damage và Dexterity tăng Block từ card. Weak giảm attack damage gây ra 25%, Vulnerable tăng attack damage nhận vào 50%, Frail giảm Block từ card 25%. Thứ tự chính xác giữa các modifier, làm tròn và hook ở build này là UNKNOWN trong database.
- **Enemy.** `moves` chứa intent và số liệu từng đòn. `attack_pattern` chứa cycle, nhánh hoặc trạng thái mà parser tìm được. `min_hp_ascension` và `damage.ascension` là các giá trị theo enemy. Khi max HP hoặc một nhánh là null, hãy tra raw trước khi gán nghĩa.
- **Ascension.** Snapshot có A0–A10. A1 tăng tần suất elite, A2 giảm hồi HP tại Ancient, A3 giảm Gold, A4 giảm số potion slot đầu run, A5 thêm curse đầu run, A6 tăng giá bỏ card, A7 giảm tần suất rare/upgraded, A8 tăng độ bền enemy, A9 tăng độ nguy hiểm của đòn đánh và A10 thêm boss cuối Act 3.

## Hệ thống nhân vật

| Nhân vật | Cơ chế có bằng chứng trong snapshot |
| --- | --- |
| Ironclad | Bloodletting đổi HP lấy Energy. Exhaust đồng thời là hành động có thể kích hiệu ứng của Dark Embrace. |
| Silent | Discard có thể kích Sly. Poison kích vào đầu lượt mục tiêu và giảm 1. Accuracy cộng damage cho Shiv. |
| Defect | Channel đưa Orb vào slot trống đầu tiên. Hết slot sẽ kích Orb đầu tiên để lấy chỗ. Glossary Evoke và Dualcast chỉ định Orb ngoài cùng bên phải. Plasma tạo Energy và bỏ qua Focus. |
| Regent | Venerate tạo Stars để trả chi phí của card. Forge lần đầu cung cấp Sovereign Blade và tăng damage của Blade theo mô tả. |
| Necrobinder | Summon gọi Osty hoặc tăng Max HP của Osty. Die For You cho Osty nhận attack damage chưa bị Block. Doom kiểm tra ngưỡng HP ở cuối lượt địch. Soul cho rút card. |

Ở cấp entity, `vars`, `spawns_cards`, `powers_applied`, `star_cost`, `energy_gain` và `hp_loss` là đầu mối để nghiên cứu resource generation/consumption. Giá trị `spawns_cards` có thể biểu thị card được nhắc tới. Chẳng hạn Accuracy nhắc Shiv trong hiệu ứng tăng damage. Hành vi cụ thể cần đọc cùng description.

- [Wiki cơ chế](https://slaythespire.wiki.gg/wiki/Slay_the_Spire_2%3AMechanics)
- [Wiki keyword](https://slaythespire.wiki.gg/wiki/Keywords_%28Slay_the_Spire_2%29)
- [Snapshot ghi phiên bản](https://github.com/ptrlrd/spire-codex/commit/c31d99db33204a97fd4ca2ff9ebf222160adb3cb)
