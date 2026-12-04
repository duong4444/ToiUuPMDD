"""Rank release-D delivery policies and replay the chosen policy on a separate workload."""
import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from build_delivery_matrix import ALL, BASE, MODULES, OUTPUT, module_sets, ordered, policy_id, write_json


@dataclass(frozen=True)
class Policy:
    install_time: frozenset
    sizes: dict
    artifact_sha256: str

    @property
    def identifier(self):
        return policy_id(self.install_time)

    @property
    def initial(self):
        return self.sizes[self.install_time]


@dataclass(frozen=True)
class Step:
    name: str
    requires: frozenset
    online: bool


@dataclass(frozen=True)
class Journey:
    identifier: str
    template: str
    mandatory: bool
    steps: tuple


@dataclass(frozen=True)
class Network:
    identifier: str
    bytes_per_second: int
    setup_ms: int = 0


@dataclass(frozen=True)
class Outcome:
    journey: Journey
    download_bytes: int
    requests: int
    wait_ms: Fraction
    failed_step: str | None
    missing_modules: frozenset


def valid_modules(names):
    if not isinstance(names, list) or any(not isinstance(name, str) for name in names):
        raise ValueError(f"Expected a list of module names: {names!r}")
    result = frozenset(names)
    if len(result) != len(names) or not result <= ALL:
        raise ValueError(f"Duplicate or unknown modules: {names!r}")
    return result


def read_matrix(data):
    if data["release"] != "D" or data["modules"] != list(MODULES) or data["size_field"] != "max_bytes":
        raise ValueError("Expected the release-D matrix with max_bytes and the configured module order")
    policies = {}
    for record in data["policies"]:
        install = valid_modules(record["install_time"])
        identifier = policy_id(install)
        if identifier in policies or record["policy"] != identifier:
            raise ValueError(f"Invalid or duplicate policy {record['policy']}")
        intervals = {}
        for state in record["states"]:
            installed = valid_modules(state["installed"])
            lo, hi = state["min_bytes"], state["max_bytes"]
            if installed in intervals or type(lo) is not int or type(hi) is not int or not 0 < lo <= hi:
                raise ValueError(f"Duplicate or invalid cumulative measurement for {identifier}: {state}")
            intervals[installed] = [lo, hi]
        if set(intervals) != {state for state in module_sets() if install <= state}:
            raise ValueError(f"Missing or unexpected state in {identifier}")
        if intervals[install] != record["initial"]:
            raise ValueError(f"Initial interval does not match the initial state in {identifier}")
        if any(a[i] > b[i] for s, a in intervals.items() for t, b in intervals.items()
               if s < t for i in (0, 1)):
            raise ValueError(f"Cumulative size decreased in {identifier}")
        policies[identifier] = Policy(install, {key: value[1] for key, value in intervals.items()},
                                      record["artifacts"]["local.apks"])
    if set(policies) != {policy_id(state) for state in module_sets()}:
        raise ValueError("All eight policies are required")
    return policies


def read_journeys(templates, seen):
    journeys = []
    for item in templates:
        template = item["id"]
        count = item["count"]
        if not template or template in seen or type(count) is not int or count < 1:
            raise ValueError(f"Invalid or reused journey template {template!r}")
        if type(item["mandatory"]) is not bool or not item["steps"]:
            raise ValueError(f"Journey {template} must define steps and a mandatory boolean")
        seen.add(template)
        steps = []
        for step in item["steps"]:
            if not step["name"] or type(step["online"]) is not bool:
                raise ValueError(f"Invalid step in {template}: {step}")
            steps.append(Step(step["name"], valid_modules(step["requires"]), step["online"]))
        if len({step.name for step in steps}) != len(steps):
            raise ValueError(f"Step names must be unique within {template}")
        journeys.extend(Journey(f"{template}-{n:03}", template, item["mandatory"], tuple(steps))
                        for n in range(1, count + 1))
    if not journeys:
        raise ValueError("Both the selection and held-out workloads need at least one journey")
    return journeys


def simulate(policy, journey, network):
    installed = policy.install_time
    downloaded = requests = 0
    failed_step = None
    missing = BASE
    for step in journey.steps:
        needed = step.requires - installed
        if not needed:
            continue
        if not step.online:
            failed_step, missing = step.name, needed
            break
        expanded = installed | needed
        downloaded += policy.sizes[expanded] - policy.sizes[installed]
        installed = expanded
        requests += 1
    wait = Fraction(downloaded * 1000, network.bytes_per_second) + network.setup_ms * requests
    return Outcome(journey, downloaded, requests, wait, failed_step, missing)


def p95(values):
    if not values:
        return None
    return sorted(values)[(95 * len(values) + 99) // 100 - 1]


def score(policy, outcomes):
    completed = [outcome for outcome in outcomes if outcome.failed_step is None]
    mandatory = [outcome for outcome in outcomes if outcome.failed_step and outcome.journey.mandatory]
    return {
        "cases": len(outcomes),
        "completed": len(completed),
        "mandatory_failures": len(mandatory),
        "mandatory_failure_steps": dict(Counter(f"{v.journey.template}/{v.failed_step}" for v in mandatory)),
        "p95_ms": p95([v.wait_ms for v in completed]),
        "mean_total_bytes": Fraction(sum(policy.initial + v.download_bytes for v in outcomes), len(outcomes)),
        "mean_requests": Fraction(sum(v.requests for v in outcomes), len(outcomes)),
    }


def constraints(policy, metrics, budget, required):
    reasons = []
    if policy.initial > budget:
        reasons.append("initial_budget_exceeded")
    if required - policy.install_time:
        reasons.append("missing_required_install_time")
    if metrics["mandatory_failures"]:
        reasons.append("mandatory_offline_journey_failed")
    if not metrics["completed"]:
        reasons.append("no_completed_journeys")
    return reasons


def order_key(policy, metrics):
    return metrics["p95_ms"], policy.initial, metrics["mean_total_bytes"], policy.identifier


def frequency_greedy(policies, journeys, budget, required):
    counts = Counter(module for journey in journeys
                     for module in frozenset().union(*(step.requires for step in journey.steps)))
    installed = required
    for module in sorted(ALL - required, key=lambda name: (-counts[name], MODULES.index(name))):
        next_set = installed | {module}
        if counts[module] and policies[policy_id(next_set)].initial <= budget:
            installed = next_set
    return policy_id(installed)


def metric_values(row):
    return {key: round(float(value), 6) if isinstance(value, Fraction) else value
            for key, value in row.items()}


def rank(policies, training, budget, required):
    reasons = {name: constraints(policy, training[name], budget, required) for name, policy in policies.items()}
    feasible = sorted((policies[name] for name, faults in reasons.items() if not faults),
                      key=lambda policy: order_key(policy, training[policy.identifier]))

    def dominates(a, b):
        a_point = (a.initial, training[a.identifier]["p95_ms"])
        b_point = (b.initial, training[b.identifier]["p95_ms"])
        return a_point != b_point and all(x <= y for x, y in zip(a_point, b_point))

    frontier = [p.identifier for p in feasible if not any(dominates(other, p) for other in feasible)]
    return [p.identifier for p in feasible], reasons, frontier


def run_study(matrix, design, budgets=None, required_override=None):
    policies = read_matrix(matrix)
    seen = set()
    samples = {split: read_journeys(design["templates"][split], seen) for split in ("selection", "holdout")}
    signatures = [{(journey.mandatory, tuple((step.requires, step.online) for step in journey.steps))
                   for journey in sample} for sample in samples.values()]
    if signatures[0] & signatures[1]:
        raise ValueError("A module/network workflow is shared by the selection and held-out templates")
    profiles = [Network(p["id"], p["bytes_per_second"], p.get("setup_ms", 0)) for p in design["networks"]]
    if not profiles or len({p.identifier for p in profiles}) != len(profiles) or any(
        not p.identifier or type(p.bytes_per_second) is not int or p.bytes_per_second <= 0
        or type(p.setup_ms) is not int or p.setup_ms < 0 for p in profiles
    ):
        raise ValueError("Network IDs must be distinct and goodput positive. Setup cost must be nonnegative.")
    limits = budgets if budgets is not None else design["budgets_bytes"]
    if not limits or len(set(limits)) != len(limits) or any(type(limit) is not int or limit < 0 for limit in limits):
        raise ValueError("Provide distinct nonnegative budgets")
    required = valid_modules(required_override if required_override is not None else design["required_install_time"])
    evaluations = []
    journey_rows = []
    for profile in profiles:
        scores = {}
        for split, journeys in samples.items():
            scores[split] = {}
            for identifier, policy in sorted(policies.items()):
                outcomes = [simulate(policy, journey, profile) for journey in journeys]
                scores[split][identifier] = score(policy, outcomes)
                for outcome in outcomes:
                    journey_rows.append({
                        "network": profile.identifier, "split": split, "policy": identifier,
                        "journey": outcome.journey.identifier, "template": outcome.journey.template,
                        "mandatory": outcome.journey.mandatory, "completed": outcome.failed_step is None,
                        "failed_step": outcome.failed_step, "missing": "+".join(ordered(outcome.missing_modules)),
                        "additional_bytes": outcome.download_bytes, "requests": outcome.requests,
                        "wait_ms": round(float(outcome.wait_ms), 6),
                    })
        training, held_out = scores["selection"], scores["holdout"]
        for budget in sorted(limits):
            ranking, reasons, frontier = rank(policies, training, budget, required)
            baselines = {
                "selector": ranking[0] if ranking else None,
                "frequency": frequency_greedy(policies, samples["selection"], budget, required),
                "all_install_time": policy_id(ALL),
                "all_on_demand": policy_id(BASE),
            }
            candidates = {}
            for name, policy in sorted(policies.items()):
                candidates[name] = {
                    "install_time": ordered(policy.install_time), "initial_bytes": policy.initial,
                    "selection_rejections": reasons[name], "selection": metric_values(training[name]),
                    "holdout_rejections": constraints(policy, held_out[name], budget, required),
                    "holdout": metric_values(held_out[name]), "local_apks_sha256": policy.artifact_sha256,
                }
            winner = baselines["selector"]
            evaluations.append({
                "network": profile.identifier, "budget_bytes": budget, "required_install_time": ordered(required),
                "status": "selected" if winner else "no_feasible_policy",
                "ranking": ranking, "pareto_frontier": frontier, "methods": baselines, "candidates": candidates,
                "build_flags": ["-PstudyVariant=D", "-PinstallTimeModules=" + ",".join(candidates[winner]["install_time"])]
                if winner else None,
            })
    return {
        "source_sha256": matrix["source_sha256"], "device_spec_sha256": matrix["device_spec_sha256"],
        "module_order": list(MODULES), "sample_sizes": {split: len(rows) for split, rows in samples.items()},
        "workload_source": design["source"],
        "networks": [{"id": p.identifier, "bytes_per_second": p.bytes_per_second, "setup_ms": p.setup_ms}
                     for p in profiles],
        "evaluations": evaluations,
    }, journey_rows


def comparison_rows(result):
    for run in result["evaluations"]:
        for method, identifier in run["methods"].items():
            candidate = run["candidates"].get(identifier, {})
            for split in ("selection", "holdout"):
                metrics = candidate.get(split, {})
                rejections = candidate.get(f"{split}_rejections", ["no_feasible_policy"])
                yield {
                    "network": run["network"], "budget_bytes": run["budget_bytes"], "method": method,
                    "split": split, "policy": identifier,
                    "install_time": "+".join(candidate.get("install_time", [])),
                    "initial_bytes": candidate.get("initial_bytes"), "feasible": not rejections,
                    "rejections": "+".join(rejections), "p95_ms": metrics.get("p95_ms"),
                    "completed": metrics.get("completed"), "cases": metrics.get("cases"),
                    "mandatory_failures": metrics.get("mandatory_failures"), "mean_total_bytes": metrics.get("mean_total_bytes"),
                }


def write_csv(path, rows):
    rows = list(rows)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", type=Path, default=OUTPUT / "matrix.json")
    parser.add_argument("--workloads", type=Path, default=Path("study/workloads.json"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/delivery-selection"))
    parser.add_argument("--budget", type=int, action="append", help="Override study budgets in bytes, repeatable")
    parser.add_argument("--require", nargs="*", choices=MODULES, help="Override the required install-time set")
    args = parser.parse_args()
    matrix_bytes, design_bytes = args.matrix.read_bytes(), args.workloads.read_bytes()
    matrix, design = json.loads(matrix_bytes), json.loads(design_bytes)
    result, journeys = run_study(matrix, design, args.budget, args.require)
    result["matrix_sha256"] = hashlib.sha256(matrix_bytes).hexdigest()
    result["workload_sha256"] = hashlib.sha256(design_bytes).hexdigest()
    args.output.mkdir(parents=True, exist_ok=True)
    write_json(args.output.resolve() / "selection.json", result)
    write_csv(args.output / "comparison.csv", comparison_rows(result))
    write_csv(args.output / "journeys.csv", journeys)
    for run in result["evaluations"]:
        methods = run["methods"]
        print(f"{run['network']} {run['budget_bytes']} B: selector={methods['selector']} frequency={methods['frequency']}")
    print(f"Results: {args.output / 'selection.json'}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(str(error))

