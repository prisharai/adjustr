"""Benchmark charts (matplotlib, static PNG).

One small-multiple panel per metric — never a dual axis. Colors follow the
backend (entity), assigned in fixed order from a CVD-validated categorical
palette (blue, aqua).
"""
from __future__ import annotations

from pathlib import Path

from benchmarks.metrics import BenchmarkResult

SURFACE = "#fcfcfb"
TEXT_PRIMARY = "#0b0b0b"
TEXT_SECONDARY = "#52514e"
SERIES = ["#2a78d6", "#1baf7a", "#eda100"]  # fixed categorical order


def plot_results(results: list[BenchmarkResult], out_dir: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    backends = [r.backend for r in results]
    colors = SERIES[: len(backends)]

    panels = [
        ("mAP@0.5", [r.map50 for r in results], "{:.3f}"),
        ("Mean recall", [r.mean_recall for r in results], "{:.3f}"),
        ("Latency (s/image)", [r.mean_latency_s for r in results], "{:.2f}"),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(10, 3.2), facecolor=SURFACE)
    for ax, (title, values, fmt) in zip(axes, panels):
        ax.set_facecolor(SURFACE)
        bars = ax.bar(backends, values, color=colors, width=0.55, zorder=3)
        ax.bar_label(bars, fmt=fmt, color=TEXT_PRIMARY, fontsize=9, padding=2)
        ax.set_title(title, color=TEXT_PRIMARY, fontsize=11)
        ax.tick_params(colors=TEXT_SECONDARY, labelsize=9)
        ax.grid(axis="y", color="#e8e7e3", linewidth=0.8, zorder=0)
        for spine in ("top", "right", "left"):
            ax.spines[spine].set_visible(False)
        ax.spines["bottom"].set_color("#d5d4cf")
        ax.margins(y=0.18)
    fig.suptitle(
        "LocateAnything-3B vs YOLOv8 — property damage detection",
        color=TEXT_PRIMARY, fontsize=12, y=1.02,
    )
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_summary.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    # Per-class AP panel (horizontal bars, grouped by class)
    classes = sorted({c for r in results for c in r.per_class})
    if not classes:
        return
    fig, ax = plt.subplots(
        figsize=(8, 0.5 * len(classes) + 1.5), facecolor=SURFACE
    )
    ax.set_facecolor(SURFACE)
    bar_height = 0.8 / len(results)
    for i, r in enumerate(results):
        offsets = [j + i * bar_height for j in range(len(classes))]
        values = [r.per_class.get(c).ap if c in r.per_class else 0.0 for c in classes]
        ax.barh(offsets, values, height=bar_height * 0.9, color=colors[i],
                label=r.backend, zorder=3)
    ax.set_yticks([j + 0.4 - bar_height / 2 for j in range(len(classes))])
    ax.set_yticklabels(classes, color=TEXT_PRIMARY, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlabel("AP@0.5", color=TEXT_SECONDARY, fontsize=9)
    ax.set_xlim(0, 1)
    ax.tick_params(colors=TEXT_SECONDARY, labelsize=9)
    ax.grid(axis="x", color="#e8e7e3", linewidth=0.8, zorder=0)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(frameon=False, labelcolor=TEXT_PRIMARY, fontsize=9)
    ax.set_title("Per-class AP@0.5", color=TEXT_PRIMARY, fontsize=11)
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_per_class.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
