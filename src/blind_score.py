"""Draft strict ephemeris comparison used only after search outputs are sealed."""

TIME_ZERO_BJD = {"bkjd":2454833., "btjd":2457000.}


def orbit_match(peak, epoch_bjd, period_days, duration_hours, time_format):
    """Compare period and observed-window phase, without giving credit for aliases.

    This is one component of the scorer, not a vetting or false-alarm filter.
    """
    base = TIME_ZERO_BJD[time_format]
    period_delta = abs(peak["period_days"] - period_days) / period_days
    phase_tolerance = duration_hours / 48.
    matches = 0
    for window in peak["windows"]:
        if window["cadences"] < 3:
            continue
        cycles = (window["epoch"] + base - epoch_bjd) / period_days
        phase_days = abs(cycles-round(cycles)) * period_days
        if phase_days <= phase_tolerance:
            matches += 1
    return {"relative_period_error":period_delta,"covered_phase_matches":matches,
            "orbit_match":period_delta <= .01 and matches >= 2}
