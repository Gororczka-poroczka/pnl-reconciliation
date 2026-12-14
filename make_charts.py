import os
import random

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd

from reconcile import reconcile

matplotlib.use("Agg")

BLUE = "#257de0"
RED = "#dc3c3d"
GREY = "#9c9c9c"
TEXT = "#191919"
TEXT_2 = "#666666"

plt.rcParams.update({
    "font.size": 11,
    "axes.edgecolor": "#cccccc",
    "axes.labelcolor": TEXT_2,
    "xtick.color": TEXT_2,
    "ytick.color": TEXT_2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "bold",
    "axes.titlesize": 13,
    "axes.titlelocation": "left",
})


def chart_pnl_by_status(result):
    data = result.groupby("status")["total_diff"].sum()
    data = data.drop("MATCHED").sort_values()
    colors = [RED if x < 0 else BLUE for x in data]

    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.barh(data.index, data.values, color=colors, height=0.6)
    ax.axvline(0, color=TEXT_2, linewidth=1)
    for i, value in enumerate(data.values):
        if value < 0:
            ax.text(value, i, f" {value:,.0f} ", va="center", ha="right", color=TEXT)
        else:
            ax.text(value, i, f" +{value:,.0f}", va="center", ha="left", color=TEXT)
    ax.set_xlim(data.min() * 1.35, max(data.max(), 0) * 1.35 + 500)
    ax.set_title("Cash difference by problem type (USDT, real minus simulated)")
    ax.set_xlabel("USDT")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig("images/pnl_by_status.png", dpi=150)
    plt.close(fig)


def chart_status_counts(result):
    data = result["status"].value_counts().drop("MATCHED").sort_values()
    matched = (result["status"] == "MATCHED").sum()

    fig, ax = plt.subplots(figsize=(9, 3.4))
    ax.barh(data.index, data.values, color=BLUE, height=0.6)
    for i, value in enumerate(data.values):
        ax.text(value, i, f" {value}", va="center", color=TEXT)
    ax.set_title(f"Problems found: {data.sum()} orders  (matched without problems: {matched})")
    ax.set_xlabel("number of orders")
    ax.set_xlim(0, data.max() * 1.2)
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig("images/status_counts.png", dpi=150)
    plt.close(fig)


def chart_slippage(result, threshold=10):
    data = result.dropna(subset=["slippage_bps"]).copy()
    data["y"] = [random.uniform(-0.35, 0.35) for _ in range(len(data))]
    normal = data[data["slippage_bps"] <= threshold]
    high = data[data["slippage_bps"] > threshold]

    fig, ax = plt.subplots(figsize=(9, 2.8))
    ax.scatter(normal["slippage_bps"], normal["y"], s=22, color=BLUE, alpha=0.5,
               label=f"normal ({len(normal)} orders)")
    ax.scatter(high["slippage_bps"], high["y"], s=40, color=RED,
               edgecolors="white", linewidths=1, label=f"too high ({len(high)} orders)")
    ax.axvline(threshold, color=TEXT, linestyle="--", linewidth=1)
    ax.text(threshold + 0.8, 0.42, f"limit {threshold} bps", color=TEXT)
    ax.set_ylim(-0.6, 0.6)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_title("Slippage per order (each dot = one order)")
    ax.set_xlabel("slippage, basis points (1 bps = 0.01%)")
    ax.legend(frameon=False, loc="lower right", ncol=2, bbox_to_anchor=(1, 1.02))
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig("images/slippage.png", dpi=150)
    plt.close(fig)


def chart_matched_cost(result):
    matched = result[result["status"] != "UNEXPECTED_FILL"]
    parts = {
        "Slippage": matched["price_effect"].sum(),
        "Fees": matched.loc[matched["status"] == "FEE_MISMATCH", "fee_effect"].sum(),
    }
    labels = list(parts.keys())
    values = list(parts.values())

    fig, ax = plt.subplots(figsize=(6, 2.6))
    ax.barh(labels, values, color=RED, height=0.5)
    for i, value in enumerate(values):
        ax.text(value, i, f" {value:,.2f} ", va="center", ha="right", color=TEXT)
    ax.axvline(0, color=TEXT_2, linewidth=1)
    ax.set_xlim(min(values) * 1.4, 0)
    ax.set_title("Execution cost the backtest did not see (USDT)")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig("images/execution_cost.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    random.seed(1)
    os.makedirs("images", exist_ok=True)
    sim = pd.read_csv("data/simulated_trades.csv", parse_dates=["timestamp"])
    fills = pd.read_csv("data/exchange_fills.csv", parse_dates=["timestamp"])
    result = reconcile(sim, fills)
    chart_pnl_by_status(result)
    chart_status_counts(result)
    chart_slippage(result)
    chart_matched_cost(result)
    print("Charts saved to images/")
