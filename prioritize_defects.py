#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from typing import Iterable


LOCATION_GLOBAL_WEIGHT = {
    "panel_interior": 0.35,
    "panel_outer_edge": 0.55,
    "panel_boom_edge": 0.65,
    "bus_face_near_boom": 0.60,
}

LOCATION_LOCAL_WEIGHT = {
    "panel_interior": 0.20,
    "panel_outer_edge": 0.70,
    "panel_boom_edge": 1.00,
    "bus_face_near_boom": 0.85,
}

SEVERITY_WEIGHT = {"partial": 0.65, "complete": 1.00}
ENVIRONMENT_WEIGHT = {"mild": 0.70, "severe": 1.00, "worst_case": 1.00}


@dataclass
class DefectObservation:
    location: str
    size_cm: float
    severity: str
    environment: str = "mild"
    confidence: float = 1.0
    label: str | None = None


def clamp(value: float, lower: float = 0.0, upper: float = 1.0) -> float:
    return max(lower, min(upper, value))


def normalize_size(size_cm: float, max_size_cm: float = 5.0) -> float:
    return clamp(size_cm / max_size_cm)


def inverse_size(size_cm: float, max_size_cm: float = 5.0) -> float:
    return 1.0 - normalize_size(size_cm, max_size_cm)


def global_score(observation: DefectObservation) -> float:
    size_term = normalize_size(observation.size_cm)
    location_term = LOCATION_GLOBAL_WEIGHT[observation.location]
    severity_term = SEVERITY_WEIGHT[observation.severity]
    environment_term = ENVIRONMENT_WEIGHT[observation.environment]
    score = (
        0.45 * size_term
        + 0.20 * location_term
        + 0.20 * severity_term
        + 0.15 * environment_term
    )
    return round(clamp(score), 2)


def local_score(observation: DefectObservation) -> float:
    edge_term = LOCATION_LOCAL_WEIGHT[observation.location]
    small_defect_term = inverse_size(observation.size_cm)
    severity_term = SEVERITY_WEIGHT[observation.severity]
    environment_term = ENVIRONMENT_WEIGHT[observation.environment]
    score = (
        0.40 * edge_term
        + 0.25 * small_defect_term
        + 0.20 * severity_term
        + 0.15 * environment_term
    )
    return round(clamp(score), 2)


def combined_priority(delta_v_score: float, e_field_score: float, confidence: float) -> float:
    uncertainty = 1.0 - clamp(confidence)
    score = 0.45 * delta_v_score + 0.45 * e_field_score + 0.10 * uncertainty
    return round(clamp(score), 2)


def recommend_action(priority_score: float, local_esd_score: float) -> str:
    if priority_score >= 0.8 or local_esd_score >= 0.9:
        return "inspect_now"
    if priority_score >= 0.6:
        return "caution_for_servicing"
    if priority_score >= 0.4:
        return "monitor"
    return "low_priority"


def build_rationale(observation: DefectObservation, delta_v_score: float, e_field_score: float) -> list[str]:
    reasons: list[str] = []

    if observation.location in {"panel_boom_edge", "bus_face_near_boom", "panel_outer_edge"}:
        reasons.append("edge-adjacent or interface-like location elevates local field concern")
    else:
        reasons.append("interior location reduces local field concern relative to edge defects")

    if observation.size_cm >= 1.5:
        reasons.append("larger defect size increases global differential charging concern")
    else:
        reasons.append("smaller defect size is consistent with stronger local field concentration")

    if observation.severity == "complete":
        reasons.append("complete damage increases consequence versus partial degradation")
    else:
        reasons.append("partial damage still merits reassessment because degraded states remain consequential")

    if observation.environment in {"severe", "worst_case"}:
        reasons.append("severe environment increases both charging and ESD consequence")

    if observation.confidence < 0.7:
        reasons.append("lower observation confidence raises follow-up value before contact or nearby operations")

    if delta_v_score > e_field_score:
        reasons.append("global concern dominates this defect ranking")
    elif e_field_score > delta_v_score:
        reasons.append("local ESD susceptibility dominates this defect ranking")
    else:
        reasons.append("global and local charging concerns are balanced")

    return reasons


def evaluate(observation: DefectObservation) -> dict:
    delta_v = global_score(observation)
    e_field = local_score(observation)
    priority = combined_priority(delta_v, e_field, observation.confidence)
    return {
        "input": asdict(observation),
        "delta_v_score": delta_v,
        "e_field_score": e_field,
        "combined_priority": priority,
        "recommended_action": recommend_action(priority, e_field),
        "rationale": build_rationale(observation, delta_v, e_field),
    }


def rank_defects(observations: Iterable[DefectObservation]) -> list[dict]:
    ranked = [evaluate(observation) for observation in observations]
    ranked.sort(key=lambda item: item["combined_priority"], reverse=True)
    for index, item in enumerate(ranked, start=1):
        item["priority_rank"] = index
    return ranked


def parse_observation(raw: dict) -> DefectObservation:
    return DefectObservation(
        location=raw["location"],
        size_cm=float(raw["size_cm"]),
        severity=raw["severity"],
        environment=raw.get("environment", "mild"),
        confidence=float(raw.get("confidence", 1.0)),
        label=raw.get("label"),
    )


def load_input(path: str) -> list[DefectObservation]:
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, dict):
        data = [data]
    return [parse_observation(item) for item in data]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Rank observed defect sites by likely charging consequence."
    )
    parser.add_argument("input", help="Path to a JSON file containing one defect or a list of defects.")
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print the ranked results.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    observations = load_input(args.input)
    ranked = rank_defects(observations)
    if args.pretty:
        print(json.dumps(ranked, indent=2))
    else:
        print(json.dumps(ranked))


if __name__ == "__main__":
    main()
