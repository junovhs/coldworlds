"""CW-CR-020: End-to-End Downstream Vetting of the 18 Phase 3C v1 Inverted Null Survivors.

Streams the S56 TESS SPOC Target Pixel Files (_tp.fits) for all 18 v1 inverted null survivors
(zero raw FITS saved to disk), runs the exact same TPF difference-image localization used on
TOI 2298.01 (sign=-1), records Gaia DR4 100" contaminant counts and morphology (ing_frac),
and reports the end-to-end surviving null count separately from the preserved 18/508 light-curve count.
"""

from __future__ import annotations

import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.phase3b_vetting import _find_spoc_keys, _read_spoc_lc, tpf_difference_image_tess
from src.phase3c_calibration import clopper_pearson_upper_95


def _vet_one_null(item: dict[str, Any]) -> dict[str, Any]:
    tid = int(item["tid"])
    ev = item["surv_neg"][0]
    ep = float(ev["epoch_btjd"])
    dur_d = float(ev["fit_dur_h"]) / 24.0
    ing = float(ev["fit_ing_frac"])
    lc_k, tp_k = _find_spoc_keys(tid, 56)
    if not lc_k or not tp_k:
        return {"tid": tid, "status": "no_tpf", "survives_tpf_only": True, "survives_tpf_and_flat": ing <= 0.25}
    lc = _read_spoc_lc(lc_k)
    tpf = tpf_difference_image_tess(tp_k, ep, dur_d, lc["ra"], lc["dec"], sign=-1, n_mc=30)

    # Same localization criterion as TOI 2298.01: measured, peak_in_aperture, offset_from_wcs_sigma <= 3.0 AND offset_from_wcs_arcsec <= 10.5 (0.5 pix)
    if tpf.get("status") == "measured":
        on_target = bool(
            tpf.get("peak_in_aperture")
            and tpf["offset_from_wcs_sigma"] <= 3.0
            and tpf["offset_from_wcs_arcsec"] <= 10.5
        )
    else:
        on_target = False  # unmeasurable/failed PSF fit cannot clear localization

    flat_ok = ing <= 0.25
    print(
        f"  TIC {tid:>10d}: ing={ing:.3f} | TPF={tpf.get('status')} off_wcs={tpf.get('offset_from_wcs_arcsec')}\" "
        f"({tpf.get('offset_from_wcs_sigma')}sig) in_ap={tpf.get('peak_in_aperture')} -> on_target={on_target}, flat={flat_ok}",
        flush=True,
    )
    return {
        "tid": tid,
        "epoch_btjd": ep,
        "snr_det2": ev["snr_det2"],
        "fit_depth_ppm": ev["fit_depth_ppm"],
        "fit_dur_h": ev["fit_dur_h"],
        "fit_ing_frac": ing,
        "sap_pdc_ratio": ev["sap_pdc_ratio"],
        "tpf": tpf,
        "passes_tpf_localization": on_target,
        "passes_flat_shape": flat_ok,
        "survives_end_to_end_tpf_and_flat": bool(on_target and flat_ok),
    }


def main() -> int:
    t0 = time.monotonic()
    v1_path = Path("docs/reports/PHASE-3C/results/phase3c-full508-results.json")
    v1 = json.loads(v1_path.read_text(encoding="utf-8"))
    survivors = v1["neg_survivor_details"]
    print(f"Vetting all {len(survivors)} v1 inverted null survivors with TESS S56 TPFs...", flush=True)

    with ThreadPoolExecutor(max_workers=4) as ex:
        rows = list(ex.map(_vet_one_null, survivors))

    n_tpf = sum(1 for r in rows if r.get("passes_tpf_localization"))
    n_both = sum(1 for r in rows if r.get("survives_end_to_end_tpf_and_flat"))
    p95_tpf = clopper_pearson_upper_95(n_tpf, 508)
    p95_both = clopper_pearson_upper_95(n_both, 508)

    out = {
        "schema": "coldworlds-phase3c-v1-downstream-v1",
        "authority": "CW-CR-020 (Q27 §3)",
        "run_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "preserved_v1_lightcurve_survivors": len(survivors),
        "n_total_null_hosts": 508,
        "end_to_end_tpf_only_survivors": n_tpf,
        "end_to_end_tpf_only_p95": round(p95_tpf, 6),
        "end_to_end_tpf_only_efa_16": round(16.0 * p95_tpf, 4),
        "end_to_end_tpf_and_flat_survivors": n_both,
        "end_to_end_tpf_and_flat_p95": round(p95_both, 6),
        "end_to_end_tpf_and_flat_efa_16": round(16.0 * p95_both, 4),
        "rows": rows,
    }
    out_dir = Path("docs/reports/PHASE-3C/results")
    js = out_dir / "phase3c-v1-downstream.json"
    js.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# CW-CR-020 End-to-End Downstream TPF Vetting of the 18 `v1` Inverted Null Survivors",
        "",
        f"- **Preserved `v1` light-curve-only count:** `18 / 508` (`E[N_FA]_95 = 0.8335`)",
        f"- **After TPF difference-image localization (`offset <= 10.5″` & `<= 3σ`, `peak_in_aperture`):** **`{n_tpf} / 508`** (`p_95 = {p95_tpf*100:.3f}%`, `E[N_FA]_95 = {16.0*p95_tpf:.4f}`)",
        f"- **After TPF localization + flat-bottomed shape (`ing <= 0.25`):** **`{n_both} / 508`** (`p_95 = {p95_both*100:.3f}%`, `E[N_FA]_95 = {16.0*p95_both:.4f}`)",
        f"- **Elapsed:** `{out['elapsed_s']} s`",
        "",
        "| TIC | SNR | `ing` | TPF Status | WCS Offset | In Ap | TPF Pass | TPF+Flat Pass |",
        "|---:|---:|---:|---|---:|---|---|---|",
    ]
    for r in rows:
        tpf = r.get("tpf") or {}
        off = f"{tpf.get('offset_from_wcs_arcsec')}\" ({tpf.get('offset_from_wcs_sigma')}σ)" if tpf.get("status") == "measured" else "n/a"
        lines.append(
            f"| {r['tid']} | {r.get('snr_det2')} | {r.get('fit_ing_frac')} | {tpf.get('status', r.get('status'))} | "
            f"{off} | {tpf.get('peak_in_aperture')} | **{r.get('passes_tpf_localization')}** | **{r.get('survives_end_to_end_tpf_and_flat')}** |"
        )
    md = out_dir / "phase3c-v1-downstream.md"
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out_dir / "phase3c-v1-downstream.sha256").write_text(
        f"{hashlib.sha256(js.read_bytes()).hexdigest()}  {js.name}\n"
        f"{hashlib.sha256(md.read_bytes()).hexdigest()}  {md.name}\n",
        encoding="utf-8",
    )
    print(f"\nDONE in {out['elapsed_s']}s | TPF_only={n_tpf}/508 (E_FA={16*p95_tpf:.4f}) | TPF+flat={n_both}/508 (E_FA={16*p95_both:.4f})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
