"""Traceable Figure 4C subset; no mechanistic parameter fitting.

Only Python standard library is needed for extraction. Original XLSX is immutable.
"""

# Support both direct CLI execution and package imports.
if __package__ in (None, ""):
    import sys
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
import xml.etree.ElementTree as ET
from zipfile import ZipFile

SHA256 = "0b884449bf3efe94afbd9b736494bb6dbc3039a112fa52f0d979cf4240a7ab00"
DOI = "https://doi.org/10.1038/s41467-025-61858-z"
URL = "https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41467-025-61858-z/MediaObjects/41467_2025_61858_MOESM4_ESM.xlsx"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}

def coordinate(column, row):
    letters = ""
    while column:
        column, remainder = divmod(column - 1, 26)
        letters = chr(65 + remainder) + letters
    return f"{letters}{row}"

def read_sheet(path, title):
    with ZipFile(path) as archive:
        strings = []
        if "xl/sharedStrings.xml" in archive.namelist():
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            strings = ["".join(n.itertext()) for n in root.findall("m:si", NS)]
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        sheet = next(n for n in workbook.findall("m:sheets/m:sheet", NS)
                     if n.attrib["name"] == title)
        rid = sheet.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        target = next(n.attrib["Target"] for n in rels if n.attrib["Id"] == rid)
        member = target.lstrip("/") if target.startswith("/") else "xl/" + target
        root = ET.fromstring(archive.read(member))
        cells = {}
        for cell in root.findall("m:sheetData/m:row/m:c", NS):
            value = cell.find("m:v", NS)
            kind = cell.attrib.get("t")
            if kind == "inlineStr":
                cells[cell.attrib["r"]] = "".join(cell.find("m:is", NS).itertext())
            elif value is not None and value.text is not None:
                text = value.text
                cells[cell.attrib["r"]] = strings[int(text)] if kind == "s" else float(text)
        return cells

def number(value):
    if not isinstance(value, (float, int)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"Missing/invalid nonnegative measurement: {value!r}")
    return float(value)

def extract(cells):
    expected = {"B13": "Figure 4C", "C15": "GSU MesoKO",
                "W15": "GSU CLDN18.2KO", "AQ15": "GSU WT",
                "B16": "hours", "V16": "hours"}
    for address, value in expected.items():
        if cells.get(address) != value:
            raise ValueError(f"Unexpected source header {address}")
    # AQ:BH has no local time column: explicitly borrow B, cross-checked with V.
    records = []
    for row in range(18, 68):
        time = number(cells.get(f"B{row}"))
        if time != number(cells.get(f"V{row}")) or time != 2 * (row - 18):
            raise ValueError("Time columns disagree or sampling changed")
        for genotype, start in [("MesoKO", 3), ("CLDN18.2KO", 23), ("WT", 43)]:
            for treatment, offset, header in [("hu8e5-CD28z", 0, "hu8e5-CD28z"),
                                               ("UTD", 12, "UTD")]:
                column = start + offset
                if cells.get(coordinate(column, 16)) != header:
                    raise ValueError("Unexpected treatment header")
                for donor, donor_offset in [("ND5", 0), ("ND4", 3)]:
                    if cells.get(coordinate(column + donor_offset, 17)) != donor:
                        raise ValueError("Unexpected donor header")
                    for replicate in range(1, 4):
                        address = coordinate(column + donor_offset + replicate - 1, row)
                        records.append(dict(genotype=genotype, treatment=treatment,
                            donor=donor, replicate=replicate, time_h=time,
                            normalized_gfp=number(cells.get(address)),
                            source_sheet="Figure 4", source_cell=address,
                            source_time_cell=f"B{row}", source_time_crosscheck=f"V{row}"))
    return records

def contrasts(records):
    """Ratio of triplicate means, baseline-normalized, within donor/genotype.

    Replicate column numbers do not establish pairing across treatment wells.
    This is relative reporter signal, not fraction of surviving cells.
    """
    groups = {}
    for record in records:
        key = (record["genotype"], record["donor"], record["time_h"], record["treatment"])
        groups.setdefault(key, []).append(record["normalized_gfp"])
    result = []
    for genotype, donor, time in sorted({k[:3] for k in groups}):
        def mean(t, treatment):
            values = groups[(genotype, donor, t, treatment)]
            if len(values) != 3:
                raise ValueError("Expected three source replicates")
            return statistics.mean(values)
        car0, utd0 = mean(0, "hu8e5-CD28z"), mean(0, "UTD")
        utd = mean(time, "UTD")
        if min(car0, utd0, utd) <= 0:
            raise ValueError("Undefined normalized reporter ratio")
        ratio = (mean(time, "hu8e5-CD28z") / car0) / (utd / utd0)
        result.append(dict(genotype=genotype, donor=donor, time_h=time,
                           relative_gfp=ratio))
    return result

def write_csv(path, records):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    digest = hashlib.sha256(args.workbook.read_bytes()).hexdigest()
    if digest != SHA256:
        raise ValueError("Source workbook hash changed; audit before accepting")
    records = extract(read_sheet(args.workbook, "Figure 4"))
    derived = contrasts(records)
    args.output.mkdir(parents=True, exist_ok=False)
    write_csv(args.output / "observations.csv", records)
    write_csv(args.output / "reporter_ratios.csv", derived)
    manifest = dict(doi=DOI, source_url=URL, sha256=digest,
        source_sheet="Figure 4", panel="4C", observation_count=len(records),
        et_ratio=3, donors=["ND5", "ND4"], replicates_per_donor_condition=3,
        source_time_unit="hours", time_range_h=[0, 98],
        time_mapping="B18:B67, cross-checked against V18:V67; WT borrows shared B clock",
        signal="Source-normalized GFP; all initial values 100; not percent survival",
        exclusions=["LINK construct", "Figure 1: unresolved time-label discrepancy"],
        limitations=["98 h source endpoint exceeds generic methods' 72-96 h",
            "No absolute antigen density or contact-to-death observations",
            "Reporter ratio is not a calibrated killing hazard"],
        terminal_reporter_ratios=[r for r in derived if r["time_h"] == 98])
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))

if __name__ == "__main__":
    main()
