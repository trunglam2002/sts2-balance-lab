"""Calculate a supplied sequence with explicit arithmetic and resource order."""
from collections import defaultdict

from update import UNKNOWN


def integer(value, label):
    if type(value) is not int or value < 0:
        raise ValueError(f"{label} must be a nonnegative integer.")
    return value


def quantities(obj, label, allow_unknown=False):
    if not isinstance(obj, dict) or any(not name.strip() for name in obj):
        raise ValueError(f"{label} must map resource names to quantities.")
    return {k: v if allow_unknown and v == UNKNOWN else integer(v, f"{label}.{k}")
            for k, v in obj.items()}


def metric(formula, before):
    if formula == UNKNOWN:
        return UNKNOWN
    if not isinstance(formula, dict):
        return integer(formula, "metric")
    if set(formula) - {"base", "terms", "hits"}:
        raise ValueError("Formula supports base, terms and hits.")
    base = integer(formula.get("base", 0), "base")
    hits = integer(formula.get("hits", 1), "hits")
    terms = quantities(formula.get("terms", {}), "terms")
    if any(before.get(k, UNKNOWN) == UNKNOWN for k in terms):
        return UNKNOWN
    return (base + sum(before[k] * v for k, v in terms.items())) * hits


def ledger(scenario):
    for field in ("game_version", "scope", "name"):
        if not isinstance(scenario.get(field), str) or not scenario[field].strip():
            raise ValueError(f"Scenario requires {field}.")
    assumptions = scenario.get("assumptions", [])
    if not isinstance(assumptions, list) or any(not isinstance(note, str) for note in assumptions):
        raise ValueError("Assumptions must be a list of strings.")
    steps = scenario.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError("Scenario requires a nonempty steps array.")
    state = quantities(scenario.get("initial", {}), "initial", allow_unknown=True)
    caps = quantities(scenario.get("caps", {}), "caps")
    for name, cap in caps.items():
        if type(state.get(name)) is int and state[name] > cap:
            raise ValueError(f"Initial {name} exceeds its supplied cap.")
    initial = dict(state)
    totals = {}
    output = []
    producers = defaultdict(list)
    chains = []
    status = "CALCULATED"
    for number, step in enumerate(steps, 1):
        label = step["label"]
        sources = step["evidence"]
        method = step.get("status", "ESTIMATED")
        if not isinstance(label, str) or not isinstance(sources, list) or not sources or any(
            not isinstance(source, str) or not source.strip() for source in sources
        ):
            raise ValueError(f"Step {number} requires label and evidence references.")
        if method not in ("VERIFIED", "ESTIMATED", UNKNOWN):
            raise ValueError(f"Step {number} has invalid evidence status.")
        spend = quantities(step.get("spend", {}), "spend", allow_unknown=True)
        gain = quantities(step.get("gain", {}), "gain", allow_unknown=True)
        metrics = step.get("metrics", {})
        if not isinstance(metrics, dict):
            raise ValueError("Metrics must be an object.")
        before = dict(state)
        deficits = {name: amount - before[name] for name, amount in spend.items()
                    if type(amount) is int and type(before.get(name)) is int and amount > before[name]}
        unresolved = [name for name, amount in spend.items()
                      if amount == UNKNOWN or (amount != 0 and before.get(name, UNKNOWN) == UNKNOWN)]
        row = {"step": number, "label": label, "before": before, "spend": spend,
               "gain": gain, "evidence": sources, "deficits": deficits, "unresolved": unresolved}
        if deficits or unresolved or method == UNKNOWN:
            row.update(status="INFEASIBLE" if deficits else UNKNOWN, after=before, metrics={})
            output.append(row)
            status = row["status"]
            break
        for name, amount in spend.items():
            if amount == 0:
                continue
            state[name] -= amount
            if producers[name]:
                chains.append({"resource": name, "prior_producers": list(producers[name]), "consumer": number})
        for name, amount in gain.items():
            if not amount:
                continue
            current = state.get(name, UNKNOWN)
            state[name] = UNKNOWN if UNKNOWN in (amount, current) else current + amount
            if name in caps and state[name] != UNKNOWN:
                state[name] = min(caps[name], state[name])
            if type(current) is int and type(state[name]) is int and state[name] > current:
                producers[name].append(number)
        results = {name: metric(formula, before) for name, formula in metrics.items()}
        for name, amount in results.items():
            previous = totals.get(name, 0)
            totals[name] = UNKNOWN if UNKNOWN in (previous, amount) else previous + amount
        row_status = UNKNOWN if UNKNOWN in (*results.values(), *(state.get(name) for name in gain)) else (
            "CALCULATED" if method == "VERIFIED" else "ESTIMATED")
        if row_status == UNKNOWN or status == UNKNOWN:
            status = UNKNOWN
        elif row_status == "ESTIMATED":
            status = "ESTIMATED"
        row.update(status=row_status, after=dict(state), metrics=results, formulas=metrics)
        output.append(row)
    complete = len(output) == len(steps) and all(row["status"] != "INFEASIBLE" and
               not row["unresolved"] for row in output) and status not in ("INFEASIBLE", UNKNOWN)
    resource_repeat = complete and bool(initial) and initial.keys() == state.keys() and all(
        type(amount) is int and type(state[name]) is int and state[name] >= amount
        for name, amount in initial.items())
    return {"name": scenario["name"], "game_version": scenario["game_version"], "scope": scenario["scope"],
            "assumptions": assumptions, "initial": initial, "final": state,
            "status": status, "complete": complete, "prefix_totals": totals,
            "totals": totals if complete else UNKNOWN, "steps": output, "resource_links": chains,
            "repeatable_by_tracked_budget": resource_repeat,
            "infinite": UNKNOWN}
