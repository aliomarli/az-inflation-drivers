"""Figures for the report. Static PNGs on a light surface, fixed colour slots."""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
from matplotlib.transforms import blended_transform_factory  # noqa: E402

from .config import FIGURES  # noqa: E402

log = logging.getLogger(__name__)

SURFACE = "#ffffff"
INK = "#191919"
INK_SOFT = "#666666"
GRID = "#e4e4e4"

CAT_COLOR = {
    "food_bev_tobacco": "#f47230",
    "non_food": "#257de0",
    "services": "#00b894",
    "total": "#191919",
}
CAT_LABEL = {
    "food_bev_tobacco": "Food, beverages, tobacco",
    "non_food": "Non-food products",
    "services": "Paid services",
    "total": "Total CPI",
}
ORDER = ["food_bev_tobacco", "non_food", "services"]

POS = "#257de0"
NEG = "#f47230"


def _style(ax, title: str, ylabel: str, subtitle: str = "") -> None:
    ax.set_facecolor(SURFACE)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=INK_SOFT, labelsize=9)
    ax.set_ylabel(ylabel, color=INK_SOFT, fontsize=9)
    full = f"{title}\n{subtitle}" if subtitle else title
    ax.set_title(full, color=INK, fontsize=12, fontweight="bold", loc="left", pad=12)


def _save(fig, name: str, outdir: Path) -> Path:
    outdir.mkdir(parents=True, exist_ok=True)
    path = outdir / name
    fig.savefig(path, dpi=150, facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)
    log.info("wrote %s", path.name)
    return path


def _label_ends(ax, items, min_gap: float = 0.06) -> None:
    """Place end-of-line labels, nudged apart vertically so they never overlap."""
    if not items:
        return
    to_axes = ax.transAxes.inverted()
    placed = [
        (x, text, color, float(to_axes.transform(ax.transData.transform((x, y)))[1]))
        for x, y, text, color in items
    ]
    placed.sort(key=lambda p: p[3])
    fracs = [p[3] for p in placed]
    for i in range(1, len(fracs)):
        fracs[i] = max(fracs[i], fracs[i - 1] + min_gap)
    overflow = fracs[-1] - 0.98
    if overflow > 0:
        fracs = [f - overflow for f in fracs]
    trans = blended_transform_factory(ax.transData, ax.transAxes)
    for (x, text, color, _), frac in zip(placed, fracs):
        ax.annotate(
            text, xy=(x, frac), xycoords=trans, xytext=(6, 0),
            textcoords="offset points", va="center", ha="left",
            fontsize=9, color=color, fontweight="bold",
        )


def plot_category_inflation(cpi: pd.DataFrame, outdir: Path = FIGURES) -> Path:
    """Each category's annual inflation rate, with the headline total for reference."""
    fig, ax = plt.subplots(figsize=(9, 5.2), facecolor=SURFACE)
    labels = []
    for cat in ORDER:
        d = cpi[cpi["category"] == cat].sort_values("year")
        ax.plot(d["year"], d["index_prev_year"] - 100, linewidth=2, color=CAT_COLOR[cat],
                marker="o", markersize=5, markeredgecolor=SURFACE, markeredgewidth=1.5)
        last = d.iloc[-1]
        labels.append((last["year"], last["index_prev_year"] - 100, CAT_LABEL[cat], CAT_COLOR[cat]))
    d = cpi[cpi["category"] == "total"].sort_values("year")
    ax.plot(d["year"], d["index_prev_year"] - 100, linewidth=1.6, color=INK, linestyle="--",
            marker="s", markersize=4, markeredgecolor=SURFACE)
    labels.append((d.iloc[-1]["year"], d.iloc[-1]["index_prev_year"] - 100, "Total CPI", INK))
    ax.axhline(0, color=GRID, linewidth=1)
    _style(ax, "Annual inflation by category, 2019-2025", "percentage points",
           "Food consistently runs hotter than the headline rate")
    ax.set_xlim(cpi["year"].min() - 0.2, cpi["year"].max() + 1.8)
    ax.set_xticks(sorted(cpi["year"].unique()))
    _label_ends(ax, labels)
    return _save(fig, "fig1_category_inflation.png", outdir)


def plot_cumulative(idx: pd.DataFrame, outdir: Path = FIGURES) -> Path:
    """Cumulative price level by category, indexed to 2019 = 100."""
    fig, ax = plt.subplots(figsize=(9, 5.2), facecolor=SURFACE)
    labels = []
    for cat in ORDER + ["total"]:
        d = idx[idx["category"] == cat].sort_values("year")
        style = dict(linewidth=1.6, linestyle="--", marker="s", markersize=4) if cat == "total" \
            else dict(linewidth=2, marker="o", markersize=5)
        ax.plot(d["year"], d["index_level"], color=CAT_COLOR[cat],
                markeredgecolor=SURFACE, markeredgewidth=1.5, **style)
        last = d.iloc[-1]
        labels.append((last["year"], last["index_level"], CAT_LABEL[cat], CAT_COLOR[cat]))
    _style(ax, "Cumulative price level, 2019 = 100", "index (2019 = 100)",
           "Seven years of compounding: a 1-2 point annual gap becomes a wide one")
    ax.set_xlim(idx["year"].min() - 0.2, idx["year"].max() + 1.8)
    ax.set_xticks(sorted(idx["year"].unique()))
    _label_ends(ax, labels)
    return _save(fig, "fig2_cumulative_index.png", outdir)


def plot_contribution(contrib: pd.DataFrame, outdir: Path = FIGURES) -> Path:
    """Stacked contribution to annual inflation, by category."""
    years = sorted(contrib["year"].unique())
    fig, ax = plt.subplots(figsize=(9, 5.2), facecolor=SURFACE)
    bottom_pos = {y: 0.0 for y in years}
    bottom_neg = {y: 0.0 for y in years}
    for cat in ORDER:
        d = contrib[contrib["category"] == cat].set_index("year").reindex(years)
        vals = d["contribution_pp"].fillna(0).values
        bases = [bottom_pos[y] if v >= 0 else bottom_neg[y] for y, v in zip(years, vals)]
        ax.bar(years, vals, bottom=bases, color=CAT_COLOR[cat], width=0.62, label=CAT_LABEL[cat])
        for y, v in zip(years, vals):
            if v >= 0:
                bottom_pos[y] += v
            else:
                bottom_neg[y] += v
    ax.axhline(0, color=INK_SOFT, linewidth=1)
    _style(ax, "Approximate contribution to annual inflation, by category",
           "percentage points",
           "Weighted by Household Survey expenditure shares; 'other' (~5%) excluded")
    ax.set_xticks(years)
    leg = ax.legend(frameon=False, fontsize=9, loc="upper right")
    for t in leg.get_texts():
        t.set_color(INK)
    return _save(fig, "fig3_contribution_stack.png", outdir)


def plot_rate_vs_contribution(contrib: pd.DataFrame, year: int, outdir: Path = FIGURES) -> Path:
    """One year, side by side: inflation rate (who ran hottest) vs contribution (who mattered most)."""
    d = contrib[contrib["year"] == year].set_index("category").reindex(ORDER)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6), facecolor=SURFACE)
    panels = [("inflation_pp", "Inflation rate (pp)", "Who ran hottest"),
              ("contribution_pp", "Contribution (pp)", "Who actually mattered")]
    for ax, (col, ylab, title) in zip(axes, panels):
        colors = [CAT_COLOR[c] for c in ORDER]
        labels = [CAT_LABEL[c] for c in ORDER]
        ax.bar(labels, d[col], color=colors, width=0.56)
        for i, v in enumerate(d[col]):
            ax.annotate(f"{v:.1f}", xy=(i, v), xytext=(0, 4), textcoords="offset points",
                        ha="center", fontsize=9, color=INK)
        _style(ax, title, ylab)
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, fontsize=8.5)
        ax.margins(y=0.18)
    fig.suptitle(f"{year}: inflation rate vs contribution to the headline number", color=INK,
                 fontsize=12, fontweight="bold", x=0.01, ha="left", y=1.04)
    fig.tight_layout()
    return _save(fig, f"fig4_rate_vs_contribution_{year}.png", outdir)


def plot_weight_check(check: pd.DataFrame, outdir: Path = FIGURES) -> Path:
    """Summed contribution vs the officially published total inflation rate."""
    fig, ax = plt.subplots(figsize=(9, 4.8), facecolor=SURFACE)
    years = check["year"].tolist()
    w = 0.35
    ax.bar([y - w / 2 for y in years], check["summed_contribution_pp"], width=w,
           color=POS, label="Summed weighted contribution")
    ax.bar([y + w / 2 for y in years], check["official_inflation_pp"], width=w,
           color=INK, label="Official total inflation")
    _style(ax, "Sanity check: weighted contributions vs the official total",
           "percentage points",
           "Gap comes from approximated weights and the excluded 'other' category")
    ax.set_xticks(years)
    leg = ax.legend(frameon=False, fontsize=9, loc="upper right")
    for t in leg.get_texts():
        t.set_color(INK)
    return _save(fig, "fig5_weight_check.png", outdir)
