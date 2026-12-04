"""Plot donor-level reporter ratios, without pooling wells as donors."""

# Support both direct CLI execution and package imports.
if __package__ in (None, ""):
    import sys
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ratios", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.ratios.open() as stream:
        rows = list(csv.DictReader(stream))
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), sharey=True)
    for axis, genotype in zip(axes, ["WT", "MesoKO", "CLDN18.2KO"]):
        for donor, color in [("ND4", "#1261a0"), ("ND5", "#cf6b22")]:
            values = sorted((float(r["time_h"]), float(r["relative_gfp"]))
                            for r in rows if r["genotype"] == genotype and r["donor"] == donor)
            axis.plot(*zip(*values), color=color, label=donor, linewidth=2)
        axis.axhline(1, color="gray", linestyle="--", linewidth=1)
        axis.set(title="GSU " + genotype, xlabel="Time (h)", xlim=(0, 98), ylim=(0, 1.3))
        axis.grid(alpha=.2)
    axes[0].set_ylabel("Relative GFP signal: CAR-T / UTD\n(each baseline normalized)")
    axes[-1].legend(title="Donor")
    fig.suptitle("Anti-CLDN18.2 hu8e5-CD28z | E:T = 3:1 | Birocchi et al. 2025, Fig. 4C")
    fig.text(.5, .015, "Ratio of triplicate means per donor. Reporter signal is not a surviving-cell fraction. Source endpoint: 98 h.", ha="center", fontsize=9)
    fig.tight_layout(rect=(0, .055, 1, .94))
    fig.savefig(args.output, dpi=180)
    plt.close(fig)

if __name__ == "__main__":
    main()
