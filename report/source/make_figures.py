"""Build the report figures from figures/data.json.

Every series is read from the frozen evidence files by extract.py; nothing here
re-runs a search or calls a model. Output is vector PDF for LaTeX inclusion.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "data.json").read_text(encoding="utf-8"))

# Colour-blind safe, one colour per experimental group. The groups form a 2x2
# design: basic/mechanism prompt crossed with screening off/on.
ARM_COLOR = {"A": "#4477AA", "B": "#EE6677", "C": "#228833", "D": "#CCBB44"}
ARM_LABEL = {
    "A": "A  basic prompt, no screen",
    "B": "B  mechanism prompt, no screen",
    "C": "C  basic prompt, screen",
    "D": "D  mechanism prompt, screen",
}
SEED_STYLE = {101: "-", 202: "--", 303: ":"}

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.size": 8.5,
        "axes.titlesize": 9,
        "axes.labelsize": 8.5,
        "legend.fontsize": 7.5,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linewidth": 0.5,
        "axes.axisbelow": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.dpi": 200,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.02,
    }
)


def fig_convergence() -> None:
    """Running best search score per step, one panel per group."""
    runs = DATA["conv200"]
    fig, axes = plt.subplots(2, 2, figsize=(6.4, 3.0), sharex=True, sharey=True)
    for ax, arm in zip(axes.flat, "ABCD"):
        for row in runs:
            if row["arm"] != arm:
                continue
            ax.plot(
                range(1, len(row["curve"]) + 1),
                row["curve"],
                SEED_STYLE[row["seed"]],
                color=ARM_COLOR[arm],
                linewidth=1.2,
                label=f"seed {row['seed']}",
            )
        ax.axhline(265.300, color="#444444", linewidth=0.8, linestyle=(0, (5, 3)))
        ax.set_title(ARM_LABEL[arm], loc="left")
        ax.set_ylim(265.08, 265.33)
        ax.set_xlim(1, 200)
        ax.xaxis.set_major_locator(MaxNLocator(4))
    axes[0, 0].annotate(
        "Best Fit 265.300",
        xy=(8, 265.300),
        xytext=(8, 265.312),
        fontsize=7,
        color="#444444",
    )
    for ax in axes[1]:
        ax.set_xlabel("search step")
    fig.supylabel("best mean bins (search)", fontsize=8, x=0.012)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    handles.append(plt.Line2D([], [], color="#444444", linewidth=0.8, linestyle=(0, (5, 3))))
    labels.append("Best Fit baseline")
    fig.legend(
        handles,
        labels,
        loc="lower center",
        ncols=4,
        frameon=False,
        bbox_to_anchor=(0.5, -0.045),
        handlelength=2.2,
    )
    fig.suptitle(
        "Search improves in every run, by at most 0.17 bins out of 265",
        fontsize=9,
        y=1.0,
    )
    fig.tight_layout(h_pad=1.1, w_pad=1.1)
    fig.savefig(HERE / "fig_convergence.pdf")
    plt.close(fig)


def fig_generalisation_gap() -> None:
    """Search gain against validation gain inside the same 200-step run."""
    prefix = DATA["prefix"]
    order = sorted(prefix.items())
    labels, s_gain, v_gain, colors = [], [], [], []
    for key, row in order:
        arm = key.split("_")[0]
        labels.append(key.replace("_", "/"))
        s_gain.append(row["search_at_60"] - row["search_at_200"])
        v_gain.append(row["validation_at_60"] - row["validation_at_200"])
        colors.append(ARM_COLOR[arm])

    x = range(len(labels))
    width = 0.4
    fig, ax = plt.subplots(figsize=(6.4, 2.2))
    ax.bar(
        [i - width / 2 for i in x],
        s_gain,
        width,
        color=colors,
        edgecolor="white",
        linewidth=0.5,
    )
    ax.bar(
        [i + width / 2 for i in x],
        v_gain,
        width,
        color=colors,
        edgecolor="white",
        linewidth=0.5,
        alpha=0.45,
        hatch="///",
    )
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylabel("mean bins saved, step 60 to 200")
    ax.set_xlabel("group / seed")
    ax.axhline(0, color="#444444", linewidth=0.8)
    ax.set_ylim(-0.012, 0.20)
    handles = [
        plt.Rectangle((0, 0), 1, 1, facecolor="#777777", edgecolor="white"),
        plt.Rectangle(
            (0, 0), 1, 1, facecolor="#777777", alpha=0.45, hatch="///", edgecolor="white"
        ),
    ]
    ax.legend(handles, ["search set", "validation set"], frameon=False, loc="upper left")
    ax.set_title(
        "Extra steps moved the search score in 9 of 12 runs but the selected rule in 1",
        fontsize=9,
        loc="left",
    )
    fig.savefig(HERE / "fig_gap.pdf")
    plt.close(fig)


def fig_or3() -> None:
    """Held-out OR3 outcome: totals per run, and where the two extremes come from."""
    or3 = DATA["final60"]["splits"]["or3"]
    bf_total = sum(or3["BF"]["counts"])
    arms, seeds = "ABCD", [101, 202, 303]

    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.1), width_ratios=[1.15, 1])

    ax = axes[0]
    labels, totals, colors = [], [], []
    for arm in arms:
        for seed in seeds:
            key = f"{arm}_seed{seed}"
            labels.append(f"{arm}/{seed}")
            totals.append(sum(or3[key]["counts"]) - bf_total)
            colors.append(ARM_COLOR[arm])
    ax.bar(range(len(labels)), totals, color=colors, edgecolor="white", linewidth=0.5)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, fontsize=6.5, rotation=90)
    ax.axhline(0, color="#444444", linewidth=0.8)
    ax.set_ylabel("OR3 bins minus Best Fit")
    ax.set_title("Total over 20 instances", fontsize=8, loc="left")
    for i, v in enumerate(totals):
        if v != 0:
            ax.text(
                i,
                v + (0.6 if v > 0 else -0.6),
                f"{v:+d}",
                ha="center",
                va="bottom" if v > 0 else "top",
                fontsize=6.5,
            )
    ax.set_ylim(-21, 15)

    ax = axes[1]
    for key, colour, marker in [
        ("B_seed101", ARM_COLOR["B"], "o"),
        ("D_seed202", ARM_COLOR["D"], "s"),
    ]:
        deltas = or3[key]["delta_to_bf"]
        ax.plot(
            range(1, len(deltas) + 1),
            deltas,
            marker,
            color=colour,
            markersize=3.4,
            linewidth=0.7,
            label=f"{key.replace('_seed', '/')}  total {sum(deltas):+d}",
        )
    ax.axhline(0, color="#444444", linewidth=0.8)
    ax.set_xlabel("OR3 instance")
    ax.set_ylabel("bins minus Best Fit")
    ax.set_title("Per instance, the two extreme runs", fontsize=8, loc="left")
    ax.set_ylim(-5.4, 3.4)
    ax.legend(frameon=False, loc="lower center", ncols=2, columnspacing=1.0, handletextpad=0.3)
    ax.xaxis.set_major_locator(MaxNLocator(5))

    fig.suptitle(
        "No intervention beats Best Fit consistently on the held-out benchmark",
        fontsize=9,
        y=1.04,
    )
    fig.savefig(HERE / "fig_or3.pdf")
    plt.close(fig)


def fig_cost() -> None:
    """What the mechanism prompt costs against what it returns."""
    search200 = json.loads(
        (HERE.parent / "repo" / "code" / "evidence" / "search-200.json").read_text(
            encoding="utf-8"
        )
    )
    agg = {}
    for run in search200["runs"]:
        m = run["metrics"]
        a = agg.setdefault(run["arm"], {"out": 0, "req": 0, "cost": 0.0, "gen": 0.0})
        a["out"] += m["output_tokens_reported"]
        a["req"] += m["generator_requests"]
        a["cost"] += m["estimated_cost_reported"]
        a["gen"] += m["generation_seconds"]

    arms = "ABCD"
    per_req = [agg[a]["out"] / agg[a]["req"] for a in arms]
    cost = [agg[a]["cost"] for a in arms]
    gen = [agg[a]["gen"] for a in arms]

    fig, axes = plt.subplots(1, 3, figsize=(6.4, 1.85))
    panels = [
        (per_req, "output tokens per request", "{:.0f}"),
        (gen, "model wait, 3 seeds (s)", "{:.0f}"),
        (cost, "token cost, 3 seeds (CNY)", "{:.2f}"),
    ]
    for ax, (vals, title, fmt) in zip(axes, panels):
        bars = ax.bar(range(4), vals, color=[ARM_COLOR[a] for a in arms], edgecolor="white")
        ax.set_xticks(range(4))
        ax.set_xticklabels(arms)
        ax.set_title(title, fontsize=8)
        top = max(vals)
        ax.set_ylim(0, top * 1.22)
        for bar, v in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                v + top * 0.03,
                fmt.format(v),
                ha="center",
                fontsize=7,
            )
    fig.suptitle(
        "The mechanism prompt costs about four times the output tokens and twice the wait",
        fontsize=9,
        y=1.06,
    )
    fig.savefig(HERE / "fig_cost.pdf")
    plt.close(fig)


if __name__ == "__main__":
    fig_convergence()
    fig_generalisation_gap()
    fig_or3()
    fig_cost()
    print("wrote fig_convergence.pdf fig_gap.pdf fig_or3.pdf fig_cost.pdf")
