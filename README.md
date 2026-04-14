# Charging-Aware Inspection Prioritization Tool

Small Python tool for ranking observed spacecraft defect sites by likely charging consequence.

It produces:

- a `delta_v_score` for spacecraft-scale differential charging concern,
- an `e_field_score` for local field concentration / ESD concern,
- a `combined_priority` used for ranking,
- and a simple recommended action.

The scoring is intentionally lightweight and trend-based:

- larger defects increase global charging concern,
- edge / boom / interface-adjacent defects increase local field concern,
- complete damage increases consequence,
- severe environments raise both scores,
- lower confidence slightly raises follow-up priority.

## Files

- `prioritize_defects.py` — single-file executable scoring engine
- `README.md` — usage notes and example input

## Requirements

- Python 3.9+

No third-party packages are required.

## Input format

Provide either one JSON object or a JSON list of objects.

Example `example_defects.json`:

```json
[
  {
    "label": "large interior complete defect",
    "location": "panel_interior",
    "size_cm": 2.5,
    "severity": "complete",
    "environment": "severe",
    "confidence": 0.95
  },
  {
    "label": "small boom-edge partial defect",
    "location": "panel_boom_edge",
    "size_cm": 0.7,
    "severity": "partial",
    "environment": "worst_case",
    "confidence": 0.8
  },
  {
    "label": "medium outer-edge complete defect",
    "location": "panel_outer_edge",
    "size_cm": 1.5,
    "severity": "complete",
    "environment": "severe",
    "confidence": 0.9
  },
  {
    "label": "small bus-near-boom defect",
    "location": "bus_face_near_boom",
    "size_cm": 0.5,
    "severity": "partial",
    "environment": "mild",
    "confidence": 0.75
  }
]
```

## Allowed values

`location`:

- `panel_interior`
- `panel_outer_edge`
- `panel_boom_edge`
- `bus_face_near_boom`

`severity`:

- `partial`
- `complete`

`environment`:

- `mild`
- `severe`
- `worst_case`

## Usage

Run on a JSON file:

```bash
python3 prioritize_defects.py example_defects.json --pretty
```

Example single-defect input:

```json
{
  "location": "panel_boom_edge",
  "size_cm": 0.7,
  "severity": "partial",
  "environment": "worst_case",
  "confidence": 0.8
}
```

Example output shape:

```json
[
  {
    "input": {
      "location": "panel_boom_edge",
      "size_cm": 0.7,
      "severity": "partial",
      "environment": "worst_case",
      "confidence": 0.8,
      "label": null
    },
    "delta_v_score": 0.47,
    "e_field_score": 0.9,
    "combined_priority": 0.64,
    "recommended_action": "inspect_now",
    "rationale": [
      "edge-adjacent or interface-like location elevates local field concern",
      "smaller defect size is consistent with stronger local field concentration",
      "partial damage still merits reassessment because degraded states remain consequential",
      "severe environment increases both charging and ESD consequence",
      "local ESD susceptibility dominates this defect ranking"
    ],
    "priority_rank": 1
  }
]
```

## Notes

- The weights are simple heuristics meant to reflect the trends described in the study.
- This is a triage tool, not a charging physics solver.
- It is designed to be easy to run, inspect, and modify for paper demos or servicing workflow prototypes.
