"""Measure leakage of the existing 60 Hz monitor; all inputs are synthetic."""
import argparse
import csv
from math import cos, pi, sqrt
from pathlib import Path
from statistics import mean

from power_quality import BASE, RATE, SAMPLES, analyze

FREQUENCIES = tuple(h / 2 for h in range(114, 127))
PHASES = 12
HARMONICS = (0.0, 0.12)


def capture(hz, start, fifth):
    """One nominal window of balanced waves; fifth is relative RMS."""
    return [
        (k / RATE, *(
            sqrt(2) * BASE * (cos(theta) + fifth * cos(5 * theta))
            for offset in range(3)
            for theta in (2 * pi * hz * k / RATE + start - 2 * pi * offset / 3,)
        ))
        for k in range(SAMPLES)
    ]


def study():
    for hz in FREQUENCIES:
        for fifth in HARMONICS:
            rows = [analyze(capture(hz, 2 * pi * j / PHASES, fifth))[0]
                    for j in range(PHASES)]
            thd = [r["thd_a_pct"] for r in rows]
            yield {
                "frequency_hz": hz,
                "true_thd_pct": 100 * fifth,
                "phase_cases": PHASES,
                "a_thd_min_pct": min(thd),
                "a_thd_mean_pct": mean(thd),
                "a_thd_max_pct": max(thd),
                "negative_sequence_max_pct": max(r["negative_sequence_pct"] for r in rows),
                "a_rms_max_abs_error_pct": 100 * max(
                    abs(r["a_pu"] / sqrt(1 + fifth**2) - 1) for r in rows),
                "windows_harmonic_flag": sum("HARMONICS" in r["flags"].split("|") for r in rows),
                "windows_unbalance_flag": sum("UNBALANCE" in r["flags"].split("|") for r in rows),
            }


def csv_text(rows):
    from io import StringIO
    out = StringIO(newline="")
    dw = csv.DictWriter(out, fieldnames=tuple(rows[0]), lineterminator="\n")
    dw.writeheader()
    for row in rows:
        dw.writerow({k: f"{v:.7f}" if isinstance(v, float) else v for k, v in row.items()})
    return out.getvalue()


def figure(rows):
    W, H, x0, x1 = 900, 580, 76, 860
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
           '<title id="title">What the 60 Hz monitor reports off nominal</title>',
           '<desc id="desc">Two plots show apparent phase-A THD for clean and 12 percent fifth-harmonic waveforms; thin whiskers show the range across the 12 window starts.</desc>',
           f'<rect width="{W}" height="{H}" fill="#0c1820" rx="16"/>',
           '<g font-family="system-ui,sans-serif" fill="#d8e7ea">',
           '<text x="32" y="40" font-size="25" font-weight="700">When a 60 Hz window misses its mark</text>',
           '<text x="32" y="64" font-size="13">3840 samples/s • 12 start phases per point • phase-A THD • synthetic balanced input</text>']
    def x(f):
        return x0 + (f - 57) / 6 * (x1 - x0)

    for true, y0, y1, ymax, title, color in (
        (0, 125, 284, 10, "Clean input · actual THD is 0%", "#57e1c2"),
        (12, 351, 510, 24, "Fifth harmonic · actual THD is 12%", "#ffc478")
    ):
        def y(v):
            return y1 - v / ymax * (y1 - y0)
        svg.append(f'<text x="{x0}" y="{y0-13}" font-size="17" font-weight="600">{title}</text>')
        for k in range(5):
            v = k * ymax / 4
            yy = y(v)
            svg.append(f'<path d="M{x0} {yy:.1f}H{x1}" stroke="#29424d"/>')
            svg.append(f'<text x="{x0-8}" y="{yy+4:.1f}" font-size="12" text-anchor="end">{v:g}%</text>')
        svg.append(f'<path d="M{x(60):.1f} {y0}V{y1}" stroke="#bfd2d8" stroke-dasharray="3 6"/>')
        svg.append(f'<path d="M{x0} {y(true):.1f}H{x1}" stroke="#8ba2a8" stroke-dasharray="5 4"/>')
        series = [r for r in rows if r["true_thd_pct"] == true]
        for r in series:
            xx = x(r["frequency_hz"])
            low, high = y(r["a_thd_min_pct"]), y(r["a_thd_max_pct"])
            svg.append(f'<path d="M{xx:.1f} {low:.1f}V{high:.1f}m-4 0h8 M{xx-4:.1f} {low:.1f}h8" stroke="{color}" opacity=".65"/>')
        points = " ".join(f'{x(r["frequency_hz"]):.1f},{y(r["a_thd_mean_pct"]):.1f}' for r in series)
        svg.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.4"/>')
        for hz in range(57, 64):
            svg.append(f'<text x="{x(hz):.1f}" y="{y1+19}" font-size="12" text-anchor="middle">{hz} Hz</text>')
    svg.append('<text x="32" y="557" font-size="13">Curve: mean. Whiskers: sampled min/max. Dashed horizontal: known input THD.</text></g></svg>')
    return "\n".join(svg) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with committed CSV and SVG without writing")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    rows = list(study())
    for name, data in (("frequency-sweep.csv", csv_text(rows)), ("frequency-sweep.svg", figure(rows))):
        p = root / name
        if args.check:
            if p.read_text(encoding="utf-8") != data:
                parser.exit(1, f"{name} does not reproduce\n")
        else:
            p.write_text(data, encoding="utf-8", newline="\n")
    print(f"{'Verified' if args.check else 'Wrote'} sweep: {len(rows) * PHASES} independent windows.")


if __name__ == "__main__":
    main()
