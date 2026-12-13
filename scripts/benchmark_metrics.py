"""Normalize existing ledger results without changing Phase 6 fixture formats."""


def normalize_turn(row):
    events = row["events"]
    hits = [event for event in events if event["type"] == "hit"]
    # Raw is the unmodified payload presented to attack(), including dynamic
    # card formulas. Modified is pre-Block and pre-HP cap.
    return dict(
        raw_damage=sum(event["base"] for event in hits),
        modified_damage=sum(event["modified"] for event in hits),
        actual_hp_damage=row["damage"],
        overkill=sum(event["overkill"] for event in hits),
        doom_executed_hp=row.get("executed_hp", 0),
        block_generated=row["block_gained"],
        effective_block=row["effective_block"],
        damage_mitigation_outside_block=sum(
            max(0, event["base"] + event["after"]["enemies"][event["source"]]["strength"]
                - event["modified"]) + event.get("bone_mitigation", 0)
            for event in events if event["type"] == "enemy_hit"),
        summon_damage_absorption=sum(event["amount"] for event in events if event["type"] == "osty_intercept"),
        hp_recovery=row["hp_recovered"],
        self_hp_loss=row["self_hp_lost"],
        hp_lost=row["hp_lost"],
        net_hp_lost=row["net_hp_lost"],
        setup_energy=row["setup_energy"],
        setup_cards=row["setup_cards"],
        energy_waste=row["energy_wasted"],
    )


def normalize(result):
    turns = [normalize_turn(row) for row in result["turns"]]
    totals = {metric: sum(row[metric] for row in turns) for metric in turns[0]}
    return dict(turns=turns, totals=totals, kill_turn=result["kill_turn"],
                termination=result["termination"], damage_milestones=result["damage_milestones"],
                milestone_reasons=result["milestone_reasons"],
                peak_turn_damage=result["peak_turn_damage"], peak_hit_damage=result["peak_hit_damage"])
