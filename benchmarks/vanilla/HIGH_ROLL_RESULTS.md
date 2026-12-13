# Tier C ? Peak quan s?t v? ?i?u ki?n acquisition

Vanilla Solo v0.111.1, Steam build 26655341. M?i deck gi? ??nh c? ba seed tr?n t?ng scenario, ch?y b?ng search ? 80 HP. B?ng ch?n l??t c? actual HP damage cao nh?t tr?n 15 replay c?a m?i deck. Median peak l? median c?a peak t?ng tr?n trong ??ng scenario c?a h?ng. Block, HP m?t r?ng v? Doom l? t?ng c?a ch?nh replay ch?a peak. ?i?u ki?n acquisition l? **ESTIMATED**, s? li?u replay l? **CALCULATED**, t? l? g?p ?? ?i?u ki?n v? ceiling tuy?t ??i l? **UNKNOWN**.

| Character ? archetype | Card th?m so v?i A Late | Relic th?m | Scenario / seed | Peak l??t | Median peak (n=3) | Effective Block | HP m?t r?ng | Doom HP |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| ironclad ? strength | TWIN_STRIKE+, TWIN_STRIKE+, DEMON_FORM+ | VAJRA, ECTOPLASM | three-target / 7102 | 190 | 134 | 20 | 5 | 0 |
| ironclad ? exhaust | ASHEN_STRIKE+, ASHEN_STRIKE+, SECOND_WIND+ | BAG_OF_PREPARATION, ECTOPLASM | scaling / 7101 | 142 | 97 | 32 | 0 | 0 |
| ironclad ? hp-loss | SPITE+, SPITE+, RUPTURE+ | ANCHOR, ECTOPLASM | scaling / 7101 | 178 | 127 | 10 | 10 | 0 |
| ironclad ? block | BODY_SLAM+, BODY_SLAM+, BARRICADE+ | ANCHOR, ECTOPLASM | scaling / 7101 | 121 | 110 | 30 | 2 | 0 |
| silent ? poison | POISONED_STAB+, POISONED_STAB+, NOXIOUS_FUMES+ | LANTERN, ECTOPLASM | scaling / 7101 | 87 | 83 | 18 | 13 | 0 |
| silent ? shiv | BLADE_DANCE+, BLADE_DANCE+, ACCURACY+ | VAJRA, ECTOPLASM | three-target / 7101 | 132 | 94 | 48 | 2 | 0 |
| silent ? discard-sly | MEMENTO_MORI, MEMENTO_MORI, TACTICIAN+ | BAG_OF_PREPARATION, ECTOPLASM | heavy-hit / 7101 | 69 | 49 | 40 | 45 | 0 |
| silent ? draw-burst | BACKFLIP+, BACKFLIP+, SPEEDSTER | LANTERN, ECTOPLASM | three-target / 7100 | 54 | 49 | 34 | 0 | 0 |
| defect ? orb-focus | BALL_LIGHTNING+, BALL_LIGHTNING+, DEFRAGMENT+ | LANTERN, ECTOPLASM | scaling / 7101 | 90 | 76 | 37 | 0 | 0 |
| defect ? frost-defense | COLD_SNAP+, COLD_SNAP+, GLACIER+ | ANCHOR, ECTOPLASM | three-target / 7100 | 42 | 41 | 52 | 0 | 0 |
| defect ? zero-recursion | CLAW+, CLAW+, ALL_FOR_ONE+ | VAJRA, ECTOPLASM | scaling / 7101 | 158 | 116 | 10 | 8 | 0 |
| defect ? energy-power | CHARGE_BATTERY+, CHARGE_BATTERY+, SUPERCRITICAL+ | BAG_OF_PREPARATION, ECTOPLASM | scaling / 7102 | 37 | 32 | 55 | 2 | 0 |
| regent ? stars | SOLAR_STRIKE+, SOLAR_STRIKE+, COMET+ | LANTERN, ECTOPLASM | scaling / 7100 | 154 | 105 | 21 | 4 | 0 |
| regent ? forge | WROUGHT_IN_WAR+, WROUGHT_IN_WAR+, FURNACE+ | VAJRA, ECTOPLASM | scaling / 7102 | 220 | 189 | 23 | 4 | 0 |
| regent ? skill-chain | LUNAR_BLAST+, LUNAR_BLAST+, MAKE_IT_SO+ | BAG_OF_PREPARATION, ECTOPLASM | scaling / 7100 | 83 | 67 | 50 | 1 | 0 |
| regent ? card-creation | SUPERMASSIVE+, SUPERMASSIVE+, PILLAR_OF_CREATION+ | LANTERN, ECTOPLASM | scaling / 7102 | 100 | 90 | 39 | 7 | 0 |
| necrobinder ? osty-summon | AFTERLIFE+, AFTERLIFE+, GRAVE_WARDEN+ | ANCHOR, ECTOPLASM | scaling / 7102 | 125 | 116 | 43 | 0 | 0 |
| necrobinder ? doom | NEGATIVE_PULSE+, NEGATIVE_PULSE+, SCOURGE+ | LANTERN, ECTOPLASM | scaling / 7102 | 41 | 39 | 46 | 0 | 305 |
| necrobinder ? soul | REAVE+, REAVE+, SOUL_STORM+ | BAG_OF_PREPARATION, ECTOPLASM | scaling / 7100 | 81 | 81 | 30 | 6 | 0 |
| necrobinder ? ethereal | DEFILE+, DEFILE+, PULL_FROM_BELOW+ | BAG_OF_PREPARATION, ECTOPLASM | scaling / 7100 | 146 | 106 | 24 | 0 | 0 |

C?c deck th?o th?m m?t Strike so v?i Tier A Late. M?i deck gi? ??nh ?? nh?n relic h? tr?, Ectoplasm v? c?c b?n sao li?t k?. Ectoplasm t?ng Energy t?ng l??t v? ??nh ??i Gold v? sau. C?n ??c c?ng ?i?u ki?n acquisition, `gameplay_strategy`, `trade_offs` v? t?ng k?t th?c tr?n trong [benchmark JSON](vanilla-benchmark.json).

- Forge h??ng l?i t? l??ng Forge t?ch l?y v? ?? Energy ??nh Sovereign Blade. M?c 220 ??n t? scaling, n?i target ?? HP v? l?ch tr?n cho ph?p setup.
- Doom c? th? k?t th?c scaling nh? x?a h?ng tr?m HP d? peak hit-based damage th?p. B?ng gi? executed HP ri?ng ?? so s?nh ??ng v?i damage.
- Discard/Sly c? peak 69 ? heavy-hit nh?ng replay ?? m?t r?ng 45 HP. Frost/Defense ??t peak 42 trong three-target, ??ng th?i c? 52 Effective Block v? m?t r?ng 0.
- Shiv h??ng l?i t? Accuracy, Vajra v? s? l? t?o Shiv ???c r?t ??ng l?c. Resource payoff c?a Zero/Recursion ph? thu?c th? t? Claw, Vulnerable v? retrieval. So s?nh median t?ng scenario v? termination tr??c khi d?ng m?t peak l?m m?c c?n b?ng.
