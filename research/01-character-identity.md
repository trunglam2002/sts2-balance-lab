# Character Identity

> Bản tái dựng từ báo cáo Deep Research đã lưu; không phải bản sao file con gốc. Snapshot v0.111.1, build 26655341, Vanilla Solo. Không có playtest.

File `STS2-Balance-Lab(1).rar` **đã giải nén và đọc được thành công**; các thư mục `data/raw`, `data/vanilla`, `data/shared`, `docs` và `export` đều có mặt, nên không cần bạn gửi lại ZIP. Snapshot khóa ở **Slay the Spire 2 v0.111.1, build 26655341, Vanilla Solo**. Manifest của bộ dữ liệu ghim Spire Codex và Spire Archive ở commit cụ thể; cả hai dự án đều mô tả dữ liệu STS2 của họ là được parse từ game files/decompiled code, trong đó Spire Codex có pipeline PCK extraction → DLL decompilation → parsing, còn Spire Archive dùng PCK + decompiled C#. [Nguồn 1](https://github.com/nkhoit/spire-archive) [Nguồn 2](https://github.com/ptrlrd/spire-codex)

Việc cố định v0.111.1 là quan trọng: đây là Major Update #3 trên main branch và nó gom nhiều thay đổi từ chuỗi beta v0.108–v0.111 vào stable branch. Patch này cũng có những thay đổi gameplay/bugfix liên quan trực tiếp tới combo và trigger, chẳng hạn fix infinite của Hellraiser + Swift Shining Strike, sửa trigger Doom, Juggling, Gold-Plated Cables và nhiều interaction khác. Vì vậy mình **không trộn dữ liệu beta v0.114/v0.115 vào benchmark**. [Nguồn 1](https://slaythespire.wiki.gg/wiki/Slay_the_Spire_2%3AV0.111.1_-_Major_Update_3) [Nguồn 2](https://steamdb.info/patchnotes/26655341/)

Dataset sau lọc multiplayer chứa 429 card riêng của năm nhân vật: Ironclad 85, Silent 86, Defect 86, Regent 86 và Necrobinder 86. Snapshot cũng có starter decks, relics, shared relics, monsters, powers, orbs, ascensions và encounter data. Các starter deck được nguồn wiki công khai xác nhận tương ứng với Ironclad 5 Strike/4 Defend/Bash; Silent 5/5/Neutralize/Survivor; Regent 4/4/Falling Star/Venerate; Necrobinder 4/4/Bodyguard/Unleash; Defect 4/4/Zap/Dualcast. [Nguồn 1](https://slaythespire.wiki.gg/wiki/Slay_the_Spire_2%3ACards)

Một giới hạn quan trọng là normalized dataset **không chứa execution logic đầy đủ cho mọi card**, và một phần upgrade description còn `UNKNOWN`. Vì vậy mình cố tình không tạo những con số turn 1–10 giả có vẻ chính xác nhưng không thể chứng minh. Đây cũng phù hợp với việc v0.111.1 có các bugfix mà text card một mình không thể biểu diễn đầy đủ, cho thấy simulator chỉ dựa trên description có thể sai interaction. [Nguồn 1](https://slaythespire.wiki.gg/wiki/Slay_the_Spire_2%3AV0.111.1_-_Major_Update_3) [Nguồn 2](https://steamdb.info/patchnotes/26655341/)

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
