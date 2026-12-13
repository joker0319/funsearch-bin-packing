"""Extract plotting data from the bundled evidence files.

Reads code/evidence/*.json and writes figures/data.json with every series the
report figures need. No model calls and no new evaluation: every number comes
from the frozen records that results.py already verifies.
"""

from __future__ import annotations

import json
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent / "repo" / "code"
EVIDENCE = CODE / "evidence"
OUT = Path(__file__).resolve().parent / "data.json"

STATUS = ["evaluated", "audit_evaluated", "behavior_skip", "text_cache_hit", "candidate_error"]


def load(name: str) -> dict:
    with open(EVIDENCE / name, encoding="utf-8") as handle:
        return json.load(handle)


def seed_scores(run: dict, means: list[float]) -> dict:
    """Mean search bins of the two programs seeded into the database.

    Parent index -1 is First Fit and -2 is Best Fit. Both are present before
    the first generation step, so a running-best curve starts from Best Fit.
    """
    return {int(k): means[idx] for k, idx in run["seed_counts"].items()}


def convergence(record: dict) -> list[dict]:
    """Running best search score per step, for every run in one study."""
    vectors = record["search_count_vectors"]
    means = [sum(v) / len(v) for v in vectors]
    rows = []
    for run in record["runs"]:
        seeds = seed_scores(run, means)
        best = seeds[-2]
        best_step = 0
        curve = []
        for step, event in enumerate(run["events"], start=1):
            status = STATUS[event[2]]
            measured = event[3]
            if measured is not None and status in ("evaluated", "audit_evaluated"):
                score = means[measured[1]]
                if score < best:
                    best = score
                    best_step = step
            curve.append(best)
        rows.append(
            {
                "arm": run["arm"],
                "seed": run["seed"],
                "best_search": run["best_search"],
                "best_step": best_step,
                "winner": run["winner"],
                "validation_counts": run["validation_counts"],
                "validation_mean": sum(run["validation_counts"]) / len(run["validation_counts"]),
                "bf_search": seeds[-2],
                "ff_search": seeds[-1],
                "curve": curve,
            }
        )
    return rows


def prefix_best(record: dict, steps: int) -> dict:
    """Best search score using only the first `steps` events of each run."""
    out = {}
    vectors = record["search_count_vectors"]
    means = [sum(v) / len(v) for v in vectors]
    for run in record["runs"]:
        best = seed_scores(run, means)[-2]
        for event in run["events"][:steps]:
            measured = event[3]
            if measured is None:
                continue
            if STATUS[event[2]] not in ("evaluated", "audit_evaluated"):
                continue
            score = means[measured[1]]
            if score < best:
                best = score
        out[f"{run['arm']}_{run['seed']}"] = best
    return out


def prefix_outcomes() -> dict:
    """Step-60 prefix versus step-200 outcome inside each 200-step run.

    This reuses the repository's own verifier so the comparison rule (top five
    by search score, then validation, then shorter code, then hash) is exactly
    the one the published numbers use. results.py raises if any reconstructed
    prompt hash or selection disagrees with the frozen record.
    """
    import contextlib
    import io
    import sys

    sys.path.insert(0, str(CODE))
    with contextlib.redirect_stdout(io.StringIO()):
        import results

        rows = results.study(200, False)

    out = {}
    for row in rows:
        prefix_search, prefix_validation, prefix_index = row["prefix"]
        out[f"{row['arm']}_{row['seed']}"] = {
            "search_at_60": prefix_search,
            "search_at_200": row["search"],
            "validation_at_60": prefix_validation,
            "validation_at_200": row["validation"],
            "prefix_winner_index": prefix_index,
            "winner_index": row["winner"]["index"],
        }
    return out


def final_outcomes() -> dict:
    """Synthetic test and OR3 totals recorded for the sealed 60-step winners."""
    final = load("final-60.json")
    return final


def main() -> None:
    search60 = load("search-60.json")
    search200 = load("search-200.json")
    probes = load("probe-count-replay.json")

    data = {
        "conv60": convergence(search60),
        "conv200": convergence(search200),
        "prefix": prefix_outcomes(),
        "final60": final_outcomes(),
        "probes": probes,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=1)

    print(f"wrote {OUT}")
    print(f"conv60 runs={len(data['conv60'])} conv200 runs={len(data['conv200'])}")
    print("\nstep-60 prefix vs step-200 (from the repository verifier)")
    print(f"{'run':9}{'s@60':>9}{'s@200':>9}{'v@60':>10}{'v@200':>10}{'s_gain':>8}{'v_gain':>8}")
    s_improved = v_improved = 0
    for key, row in sorted(data["prefix"].items()):
        s_gain = row["search_at_60"] - row["search_at_200"]
        v_gain = row["validation_at_60"] - row["validation_at_200"]
        s_improved += s_gain > 1e-9
        v_improved += v_gain > 1e-9
        print(
            f"{key:9}{row['search_at_60']:9.3f}{row['search_at_200']:9.3f}"
            f"{row['validation_at_60']:10.3f}{row['validation_at_200']:10.3f}"
            f"{s_gain:8.3f}{v_gain:8.3f}"
        )
    print(f"improved after step 60: search {s_improved}, validation {v_improved} of 12")


if __name__ == "__main__":
    main()
