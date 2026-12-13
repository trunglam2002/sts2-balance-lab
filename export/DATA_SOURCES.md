# Data sources

## Spire Codex

Nguồn chính lấy từ commit `c31d99db33204a97fd4ca2ff9ebf222160adb3cb`, với thông điệp cập nhật dữ liệu main lên v0.111.1. Extraction manifest ghi Steam build 26655341. Mega Crit xác nhận v0.111.1 là bản cập nhật main. [Commit](https://github.com/ptrlrd/spire-codex/commit/c31d99db33204a97fd4ca2ff9ebf222160adb3cb) · [Patch notes](https://store.steampowered.com/news/app/2868840/view/708914425087656392?l=english)

Pipeline của nguồn đọc PCK/localization và các model C# decompile. JSON tiếng Anh có card, delta nâng cấp, một phần mô tả nâng cấp, starter, relic, power, Ascension và state machine của nhiều enemy. Trường rỗng và chênh lệch giữa mô tả với hành vi runtime là giới hạn của lớp trích xuất. API công khai và bản ZIP hữu ích để khảo sát. Bản benchmark dùng file Git cố định vì API cập nhật theo deployment. [Repository](https://github.com/ptrlrd/spire-codex) · [API](https://spire-codex.com/developers)

Spire Codex dùng PolyForm Noncommercial 1.0.0 ở commit được khóa. Bản giấy phép và notice nằm cùng raw. Văn bản trò chơi thuộc Mega Crit. Việc tải được dữ liệu không xác định quyền cấp phép lại nội dung game. [Giấy phép](https://github.com/ptrlrd/spire-codex/blob/c31d99db33204a97fd4ca2ff9ebf222160adb3cb/LICENSE.md)

## Spire Archive

Commit `c63cdde07cdcb54dfd578e1c1b82326c9c9bc0dd`. Hai file card/relic hiện tại có Git blob SHA trùng các file tương ứng trong `data/sts2/history/0.111.1/`. Bảng character và mechanics đi cùng commit nhưng có phiên bản riêng là UNKNOWN. Nguồn cũng trích xuất từ PCK và C# decompile, nên có thể chia sẻ lỗi chung với Codex. Card có delta nâng cấp, template và biến riêng. Nhãn relic pool gồm event và có thể khác quy ước Codex. Không thấy tệp giấy phép tại root commit khảo sát. [Repository](https://github.com/nkhoit/spire-archive/tree/c63cdde07cdcb54dfd578e1c1b82326c9c9bc0dd) · [Lịch sử](https://github.com/nkhoit/spire-archive/blob/c63cdde07cdcb54dfd578e1c1b82326c9c9bc0dd/data/sts2/history/versions.json)

## Wiki, database và logic thực thi

- Wiki.gg mô tả cơ chế và keyword, hữu ích để tra cách diễn giải. Trang sống có thể mô tả patch khác, nên độ khớp build của từng trang là UNKNOWN. [Mechanics](https://slaythespire.wiki.gg/wiki/Slay_the_Spire_2%3AMechanics) · [Keywords](https://slaythespire.wiki.gg/wiki/Keywords_%28Slay_the_Spire_2%29)
- Untapped và trang card Codex hỗ trợ đối chiếu trực quan. Trong pipeline, dữ liệu upgrade được lấy từ snapshot Git. [Untapped](https://sts2.untapped.gg/en/patch-notes/v0.114.0?tab=notes) · [Codex cards](https://spire-codex.com/cards)
- Bản decompile công khai của Hexpion mô tả model và kiến trúc runtime. Build khớp với 26655341 là UNKNOWN, nên nguồn này chỉ dùng để khảo sát. Manifest Codex chứa danh sách và hash file decompile, giúp xác định file cần xem khi có assembly đúng build. State machine quái từ Codex đã được giữ trong database. [Kiến trúc decompile](https://github.com/Hexpion/Slay-the-spire-2/blob/main/Slay%20the%20Spire%202/ARCHITECTURE.md)


[data/manifest.json](../data/manifest.json) records the input URLs and hashes. Raw inputs are retrieved locally for a deep audit. [Spire Codex license](../licenses/Spire-Codex.md)
