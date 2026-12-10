"""Read-only audit of P1-CAL, with distinct Kepler DR25 long-cadence quarters."""
import argparse
import gzip
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from src.injection import plan
from src.transit_consistency import passes

MANIFEST_SHA = "84c723fa59db0f22c616a360be5a11935f46c4db56bc5b88480fc8994ce206a3"
QUARTER_SOURCE = "https://archive.stsci.edu/kepler/cbv.html"
QUARTERS = dict(zip("""
2009131105131 2009166043257 2009259160929 2009350155506 2010078095331
2010174085026 2010265121752 2010355172524 2011073133259 2011177032512
2011271113734 2012004120508 2012088054726 2012179063303 2012277125453
2013011073258 2013098041711 2013131215648
""".split(), range(18)))
# Transitional Q4 product: NASA/Ames DR25 primary FITS header (QUARTER=4).
QUARTERS["2010009091648"] = 4


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def quarters(receipt):
    matched = set()
    for segment in receipt["segments"]:
        m = re.fullmatch(r"kplr(\d{9})-(\d{13})_llc\.fits", Path(segment["key"]).name)
        require(m and int(m[1]) == receipt["archive_id"] and m[2] in QUARTERS,
                f"Unidentified Kepler long-cadence file: {segment['key']}")
        if segment["cadences"] > 0:
            matched.add(QUARTERS[m[2]])
    return sorted(matched)


def audit(manifest_path, reused_path, run):
    progress = json.loads((run / "progress.json").read_bytes())
    require(not (run / "HALT.json").exists(), "HALT present; do not publish normally")
    done = (run / "DONE").exists()
    require(progress["state"] in ("running", "finished"), "Run did not finish normally")
    require(not done or progress["state"] == "finished", "DONE with inconsistent progress")
    manifest_bytes = manifest_path.read_bytes()
    require(sha(manifest_bytes) == MANIFEST_SHA, "Manifest does not match frozen CAL list")
    enrolled = {t["archive_id"] for t in json.loads(manifest_bytes)["targets"]}
    require(len(enrolled) == 500 == progress["stars_total"], "Wrong manifest size")
    reused = {t["archive_id"] for t in json.loads(reused_path.read_bytes())["targets"]}
    require(len(reused) == 32 == progress["stars_before"], "Wrong reused cohort")
    new = [int(m[1]) for m in re.finditer(r"^done (\d+) \d+s$", (run / "run.log").read_text(), re.M)]
    new = new[:progress["done"]]
    ids = set(new) | reused
    require(len(new) == len(set(new)) == progress["done"] and not reused.intersection(new),
            "Log and progress mismatch")
    require(ids <= enrolled, "Log contains a target not on frozen list")
    truth = {k: plan(k, 131.5) for k in enrolled}
    planned = {k for k in truth if truth[k] is not None}
    require(len(planned) == 34, "Wrong planned injection count")
    seal_hash = None
    sealed = None
    bundle_records = {}
    if done:
        seal_blob = (run / "sealed.json").read_bytes()
        sealed = json.loads(seal_blob)
        seal_hash = sha(seal_blob)
        require(sealed["shard"] == "P1-CAL" and sealed["shard_sha256"] == MANIFEST_SHA
                and sealed["stars_total"] == 500 and sealed["stars_processed"] == len(ids)
                and len(ids) + progress["failed"] == 500,
                "Seal did not verify against manifest and progress")
        bundle = (run / "receipts.jsonl.gz").read_bytes()
        require(sha(bundle) == sealed["bundle_sha256"], "Compressed bundle hash mismatch")
        for line in gzip.decompress(bundle).splitlines():
            k = json.loads(line)["archive_id"]
            require(k not in bundle_records, f"Duplicate {k} in sealed bundle")
            bundle_records[k] = line
        require(set(bundle_records) == ids
                and set(sealed["receipts"]) == {f"{k}.json" for k in ids},
                "Seal keys did not match completed targets")
    entries, injection_rows, pool = [], [], []
    for k in sorted(ids):
        blob = (run / "receipts" / f"{k}.json").read_bytes()
        rec = json.loads(blob)
        require(rec["archive_id"] == k and rec["mission"] == "Kepler" and rec["coverage"]
                and b"inject" not in blob.lower(), f"Invalid search receipt for {k}")
        q = quarters(rec)
        digest = sha(blob)
        if sealed:
            require(bundle_records[k] == blob.strip() and digest == sealed["receipts"][f"{k}.json"],
                    f"Receipt does not match seal/bundle for {k}")
        ip = run / "injections" / f"{k}.json"
        require(ip.exists() == (k in planned), f"Injection presence mismatch for {k}")
        row = dict(kic=k, quarters=q, reused_repilot=k in reused, sha256=digest, planted=k in planned)
        entries.append(row)
        if k in planned:
            injected = ip.read_bytes()
            require(json.loads(injected) == truth[k], f"Injection truth mismatch for {k}")
            if sealed:
                from src.control_bench import score_control
                tr = truth[k]
                res = score_control({"pl_name": f"inj-{k}", "pl_orbper_days": tr["period_days"],
                                     "pl_tranmid_bjd": tr["epoch"] + 2454833.0,
                                     "pl_trandur_hr": tr["duration_hours"]}, rec)
                injection_rows.append(dict(kic=k, truth=tr, truth_sha256=sha(injected), quarters=len(q),
                                           observed=res["transits_observed"], recovered_by=res["recovered_by"]))
        elif sealed:
            peaks = [p for p in rec["periodic"]["peaks"] if passes(p)]
            if peaks:
                pool.append(dict(kic=k, quarters=len(q), peaks=peaks))
    if sealed:
        from collections import Counter
        def injection_key(row):
            return tuple(row[key] for key in ("period_days", "radius_earth", "depth_approx",
                                              "transits_observed", "recovered_by"))
        actual = [dict(period_days=r["truth"]["period_days"], radius_earth=r["truth"]["radius_earth"],
                       depth_approx=r["truth"]["depth_approx"], transits_observed=r["observed"],
                       recovered_by=r["recovered_by"]) for r in injection_rows]
        require(sealed["injections"]["n"] == len(actual)
                and sealed["injections"]["recovered"] == sum(r["recovered_by"] is not None for r in actual)
                and Counter(map(injection_key, actual)) == Counter(map(injection_key, sealed["injections"]["results"])),
                "Re-scored injection results do not match the seal")
    return dict(audited_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                manifest_sha256=MANIFEST_SHA, progress=progress, verified=len(ids), new=len(new),
                quarter_source=QUARTER_SOURCE, reused=len(reused), sealed=done, seal_sha256=seal_hash,
                bundle_sha256=sealed["bundle_sha256"] if sealed else None,
                below_eight=[r for r in entries if len(r["quarters"]) < 8], receipts=entries,
                injections=injection_rows, unmodified_vetting_pool=pool)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest", type=Path)
    ap.add_argument("reused", type=Path)
    ap.add_argument("run", type=Path)
    args = ap.parse_args()
    print(json.dumps(audit(args.manifest, args.reused, args.run), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
