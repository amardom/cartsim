"""Reproduce digitized Majzner S10b/c means, with explicit calibration/observation limits."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import struct
import subprocess
import zipfile

from PIL import Image
from study_support import atomic_json, digest
from validate_coculture import require

ARMS = ("CD28z", "41BBz", "CD28HT_41BBz")
MODELS = ("shared_nonkill_ratio", "construct_specific_ratio")
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/cd19/majzner2020"

def observations(data=DATA):
    with (data / "published_means.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == 6, "Need six published means")
    result = {}
    for row in rows:
        key = row["panel"], row["construct"]
        require(key not in result and key[0] in ("S10b", "S10c") and key[1] in ARMS,
                "Missing/duplicate published mean")
        y0, yr, value = (float(row[k]) for k in
                         ("axis_zero_y_px", "axis_reference_y_px", "axis_reference_value"))
        top, fill = float(row["bar_top_y_px"]), float(row["first_fill_y_px"])
        scale = (y0 - yr) / value
        mean, bound = float(row["mean_fraction"]), float(row["absolute_digitization_bound"])
        require(all(math.isfinite(v) for v in (y0, yr, value, top, fill, mean, bound))
                and scale > 0 and 0 < mean < 1 and 0 < bound < 1, "Invalid digitization")
        require(abs(top - (fill - 1)) < 1e-12 and abs(mean - (y0 - top) / scale) < 1e-12
                and abs(bound - 2 / scale) < 1e-12, "Digitization does not match source coordinates")
        result[key] = {"mean": mean, "reading_bound": bound}
    return result

def source_bitmap(supplement):
    provenance = json.loads((DATA / "provenance.json").read_text())
    require(digest(supplement) == provenance["supplement_sha256"], "Changed source supplement")
    with zipfile.ZipFile(supplement) as archive:
        emf = archive.read(provenance["emf_member"])
    require(hashlib.sha256(emf).hexdigest() == provenance["emf_sha256"], "Changed source figure")
    offset = provenance["bitmap_record_offset"]
    require(struct.unpack_from("<I", emf, offset)[0] == 114, "Expected original EMF bitmap record")
    off_info, len_info, off_bits, len_bits = struct.unpack_from("<IIII", emf, offset + 84)
    info = emf[offset + off_info:offset + off_info + len_info]
    bits = emf[offset + off_bits:offset + off_bits + len_bits]
    bitmap = struct.pack("<2sIHHI", b"BM", 14 + len(info) + len(bits), 0, 0, 14 + len(info)) + info + bits
    require(hashlib.sha256(bitmap).hexdigest() == provenance["bitmap_sha256"], "Changed native source panel")
    image = Image.open(io.BytesIO(bitmap)).convert("RGB")
    require(list(image.size) == provenance["bitmap_size"], "Changed source resolution")
    # Recheck the manually reviewed fill edges against the source's solid bar colours.
    boxes = {"S10b": ((44, 87), (101, 144), (157, 201)),
             "S10c": ((244, 287), (301, 344), (357, 400))}
    colours = ((255, 127, 127), (127, 127, 255), (255, 127, 255))
    with (DATA / "published_means.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        index = ARMS.index(row["construct"])
        left, right = boxes[row["panel"]][index]
        first = next(y for y in range(10, 120)
                     if sum(image.getpixel((x, y)) == colours[index]
                            for x in range(left + 3, right - 3)) > 12)
        require(first == int(row["first_fill_y_px"]), "Digitized bar does not match original image")
    return image

def rates_for(observed, model, arm):
    require(model in MODELS and arm in ARMS, "Unknown reproduction condition")
    p = observed["S10b", arm]["mean"]
    q = observed["S10c", "CD28z" if model == MODELS[0] else arm]["mean"]
    # Gauge choice only: baseline total hazard=1/model minute. Fractions do not identify time.
    if model == MODELS[0]:
        nonkill = 1 - observed["S10b", "CD28z"]["mean"]
        kill = nonkill * p / (1 - p)
        detach, loss = nonkill * (1 - q), nonkill * q
    else:
        kill, detach, loss = p, (1 - p) * (1 - q), (1 - p) * q
    return kill, detach, loss

def audit_case(path, rates, wells, seed, horizon):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == wells, "Incomplete virtual wells")
    counts = Counter()
    for i, row in enumerate(rows):
        require(int(row["well_id"]) == i and int(row["seed"]) == seed + i, "Changed well identity")
        outcome, time = row["outcome"], float(row["time_min"])
        require(outcome in ("target_death", "detachment", "effector_death", "censored")
                and math.isfinite(time) and 0 <= time <= horizon, "Invalid simulated outcome")
        counts[outcome] += 1
    require(counts["censored"] == 0, "Unexpected unresolved normalized-time simulation")
    total_rate = sum(rates)
    require(math.isfinite(total_rate) and total_rate > 0, "Invalid reference hazard")
    waits = sorted(float(row["time_min"]) * total_rate for row in rows)
    # DKW on the full normalized waiting-time CDF, alpha=1e-9 (not a fitted tolerance).
    cdf_error = max(max(abs(i / wells + math.expm1(-t)),
                        abs((i + 1) / wells + math.expm1(-t))) for i, t in enumerate(waits))
    require(cdf_error <= math.sqrt(math.log(2e9) / (2 * wells)),
            "Exported times disagree with exponential first-event law")
    n = wells - counts["target_death"]
    require(n > 0, "No nonlytic observations")
    return {"counts": dict(counts), "waiting_cdf_error": cdf_error, "lytic_fraction": counts["target_death"] / wells,
            "effector_death_given_nonlytic": counts["effector_death"] / n,
            "mc_hoeffding_radius_95": {"lytic_fraction": math.sqrt(math.log(40) / (2 * wells)),
                                      "effector_death_given_nonlytic": math.sqrt(math.log(40) / (2 * n))},
            "csv_sha256": digest(path)}

def plot(out, observed, cases):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.7))
    labels = ["CD28z", "4-1BBz", "CD28 H/T\n4-1BBz"]
    for ax, panel, metric, title in zip(axes, ("S10b", "S10c"),
            ("lytic_fraction", "effector_death_given_nonlytic"),
            ("Lytic conjugates", "Effector death among nonlytic conjugates")):
        xs = list(range(3))
        ax.errorbar([x - .16 for x in xs], [observed[panel, a]["mean"] for a in ARMS],
                    yerr=[observed[panel, a]["reading_bound"] for a in ARMS], fmt="s",
                    color="black", capsize=4, label="Published mean (digitized)")
        for model, offset, colour, marker, name in zip(MODELS, (0, .16),
                ("#d46921", "#156799"), ("o", "^"),
                ("Shared nonkill ratio", "Construct-specific fit")):
            group = [next(c for c in cases if c["model"] == model and c["construct"] == a) for a in ARMS]
            ax.errorbar([x + offset for x in xs], [c["simulation"][metric] for c in group],
                        yerr=[c["simulation"]["mc_hoeffding_radius_95"][metric] for c in group],
                        fmt=marker, color=colour, capsize=3, label=name)
        ax.set_xticks(xs, labels)
        ax.set_ylim(0, .8 if panel == "S10b" else .21)
        ax.set_ylabel("Fraction")
        ax.set_title(title)
        ax.grid(axis="y", alpha=.2)
    axes[0].legend(loc="lower left", fontsize=9)
    fig.suptitle("CD19 CAR-T / NALM6: reproduction of published outcome summaries", fontsize=14)
    fig.text(.04, .065, "Black bars: image-reading bounds, not biological confidence intervals. Model bars: Monte Carlo bounds only.\n"
             "Paper: 6 experiments / 2 donors. Ratios fitted to published means; no independent biological validation.\n"
             "Shared model fits S10b for every construct and S10c for CD28z only; other S10c means are cross-observable checks.", fontsize=9)
    fig.tight_layout(rect=(0, .19, 1, .93))
    fig.savefig(out / "comparison.png", dpi=200)
    plt.close(fig)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--executable", type=Path, required=True)
    parser.add_argument("--supplement", type=Path, required=True)
    parser.add_argument("--wells", type=int, default=30000)
    args = parser.parse_args()
    require(100 <= args.wells <= 1000000, "Need 100..1000000 virtual wells per condition")
    observed = observations()
    image = source_bitmap(args.supplement)
    exe, out = args.executable.resolve(strict=True), args.output.resolve()
    sources = [ROOT / "CMakeLists.txt", *sorted(ROOT.glob("src/*.cpp")),
               *sorted(ROOT.glob("include/cartffront/*.hpp")), Path(__file__).resolve(),
               ROOT / "python/study_support.py", ROOT / "python/validate_coculture.py",
               *sorted(DATA.glob("*"))]
    identity = {"engine_sha256": digest(exe), "supplement_sha256": digest(args.supplement),
                "sources": {str(p.relative_to(ROOT)): digest(p) for p in sources if p.is_file()}}
    out.mkdir(parents=True, exist_ok=False)
    manifest = {"status": "running", "schema": "majzner_mean_reproduction_v1", "identity": identity,
                "wells_per_condition": args.wells, "raw_event_data_available": False,
                "calibration_scope": "Apparent competing-outcome ratios of selected conjugates only",
                "absolute_time_scale_calibrated": False, "independent_validation": False,
                "observation_assumptions": ["Initially contacting eligible pairs", "Constant effective competing hazards",
                     "Terminal outcome approximation; no PI-delay or six-frame selection model",
                     "Normalized clock gauge; model event times are not experimental PI times"]}
    atomic_json(out / "manifest.json", manifest)
    try:
        image.save(out / "source_panels.png")
        cases = []
        for m, model in enumerate(MODELS):
            for a, arm in enumerate(ARMS):
                rates = rates_for(observed, model, arm)
                horizon, seed = 50 / sum(rates), 1000000 + m * 1000000 + a * 100000
                path = out / f"{model}_{arm}.csv"
                command = [str(exe), str(path), str(seed), str(args.wells),
                           *[str(v) for v in rates], str(horizon), "v1"]
                proc = subprocess.run(command, capture_output=True, text=True)
                (out / f"{model}_{arm}.log").write_text(proc.stdout + proc.stderr)
                require(proc.returncode == 0, "Microwell engine failed")
                simulation = audit_case(path, rates, args.wells, seed, horizon)
                p, q = rates[0] / sum(rates), rates[2] / (rates[1] + rates[2])
                for metric, expected in (("lytic_fraction", p), ("effector_death_given_nonlytic", q)):
                    require(abs(simulation[metric] - expected) <= simulation["mc_hoeffding_radius_95"][metric],
                            "Simulation inconsistent with exact competing-outcome law")
                cases.append({"model": model, "construct": arm, "normalized_rates": rates,
                              "seed": seed, "horizon_model_min": horizon, "simulation": simulation,
                              "analytic": {"lytic_fraction": p, "effector_death_given_nonlytic": q}})
                print(f"Audited {model}: {arm}", flush=True)
        require(digest(exe) == identity["engine_sha256"] and all(
            digest(ROOT / p) == h for p, h in identity["sources"].items()), "Sources changed during run")
        atomic_json(out / "cases.json", cases)
        plot(out, observed, cases)
        lines = ["# Published microwell outcome-summary reproduction", "",
                 "Majzner et al. 2020, supplementary Figure 10b/c; approximate digitized bar means.",
                 "This is a summary-conditioned virtual assay, not a replication from raw event histories.", "",
                 "| Construct | Published lytic mean | Published T-death/nonlytic mean | Shared-ratio prediction | Construct-specific prediction |",
                 "|---|---:|---:|---:|---:|"]
        for arm in ARMS:
            common = next(c for c in cases if c["model"] == MODELS[0] and c["construct"] == arm)
            free = next(c for c in cases if c["model"] == MODELS[1] and c["construct"] == arm)
            lines.append(f"| {arm} | {observed['S10b',arm]['mean']:.4f} | {observed['S10c',arm]['mean']:.4f} | "
                         f"{common['simulation']['effector_death_given_nonlytic']:.4f} | "
                         f"{free['simulation']['effector_death_given_nonlytic']:.4f} |")
        lines += ["", "## Interpretation", "",
                  "The shared model keeps detachment and effector-death hazards fixed and changes target-killing hazard to fit each lytic mean.",
                  "It predicts the SAME effector-death fraction among nonlytic conjugates for every construct in the terminal-outcome limit.",
                  "The digitized publication means decrease across constructs; changing killing alone cannot reproduce all these point summaries under this observation model.",
                  "The construct-specific model fits both fractions per construct. Its agreement is an in-sample reproduction by construction, not a prediction or validation.",
                  "No significance test is inferred from image-reading or Monte Carlo bounds. The six paired experiments involve only two donors; no donor IDs, denominators or raw histories were available.",
                  "Published assay: 10-12 h, 10-min imaging, proximity for >=6 frames, PI influx readout. These selection/marker processes are not implemented by this terminal-outcome adapter.",
                  "Therefore the parameters are apparent outcome ratios, not separately calibrated attack, recognition, effector-death or detachment rates. A common hazard multiplier is unidentifiable.",
                  "Non-lytic unresolved contacts may be present in the experimental denominator; the terminal approximation assumes these can be neglected. This needs raw-data verification.",
                  "No experimental PI-time distribution, antigen-density law, spatial trajectory, tumor growth or patient relapse is reproduced here.",
                  "The missing source-level information is listed in docs/majzner_microwell_reproduction.md. Original videos and biological parameter defaults are unchanged."]
        (out / "report.md").write_text("\n".join(lines) + "\n")
        manifest.update(status="complete", virtual_wells=len(cases) * args.wells,
                        artifacts={p.name: digest(p) for p in out.iterdir() if p.is_file() and p.name != "manifest.json"})
        atomic_json(out / "manifest.json", manifest)
    except BaseException as error:
        manifest.update(status="failed", error=str(error))
        atomic_json(out / "manifest.json", manifest)
        raise

if __name__ == "__main__":
    main()
