"""Three-phase waveform diagnostics for uniformly sampled 60 Hz fixtures."""
import argparse
import cmath
import csv
import math
from pathlib import Path

HZ = 60
SAMPLES = 64
RATE = HZ * SAMPLES
BASE = 277.0
A = cmath.exp(2j * math.pi / 3)


def phasor(samples, order=1):
    n = len(samples)
    return math.sqrt(2) / n * sum(
        v * cmath.exp(-2j * math.pi * order * k / n) for k, v in enumerate(samples)
    )


def sequences(a, b, c):
    return (a+b+c)/3, (a+A*b+A*A*c)/3, (a+A*A*b+A*c)/3


def analyze(rows, base=BASE):
    """One nominal cycle per window. No resampling or missing-data imputation."""
    if not math.isfinite(base) or base <= 0:
        raise ValueError("Base RMS must be positive and finite")
    if len(rows) < SAMPLES or len(rows) % SAMPLES:
        raise ValueError("Expected whole nominal cycles at 3840 samples/s")
    t0 = rows[0][0]
    for k, row in enumerate(rows):
        if not all(map(math.isfinite, row)) or abs(row[0] - t0 - k/RATE) > 1e-7:
            raise ValueError(f"Invalid or missing timestamp/sample at row {k}")
    report = []
    for j in range(0, len(rows), SAMPLES):
        phases = list(zip(*(r[1:] for r in rows[j:j+SAMPLES])))
        rms = [math.sqrt(sum(v*v for v in p)/SAMPLES)/base for p in phases]
        fundamental = [phasor(p) for p in phases]
        _, pos, neg = sequences(*fundamental)
        thd = [math.sqrt(sum(abs(phasor(p,o))**2 for o in range(2,16)))/abs(f)
               if abs(f)>base*1e-6 else None for p,f in zip(phases,fundamental)]
        flags = [x for enabled,x in [(min(rms)<.90,"SAG"),(max(rms)>1.10,"SWELL"),
                 (abs(pos)>base*1e-6 and abs(neg)/abs(pos)>.025,"UNBALANCE"),
                 (any(t is not None and t>.05 for t in thd),"HARMONICS")] if enabled]
        report.append(dict(cycle=j//SAMPLES,time_s=rows[j][0],a_pu=rms[0],b_pu=rms[1],c_pu=rms[2],
                           negative_sequence_pct=100*abs(neg)/abs(pos) if abs(pos)>base*1e-6 else None,
                           thd_a_pct=100*thd[0] if thd[0] is not None else None,
                           flags="|".join(flags)))
    return report


def events(report, min_cycles=2):
    result=[]
    tags=sorted({f for r in report for f in r["flags"].split("|") if f})
    for tag in tags:
        start=None
        for i,r in enumerate([*report,{"flags":""}]):
            if tag in r["flags"].split("|"):
                if start is None:
                    start=i
            elif start is not None:
                if i-start>=min_cycles:
                    result.append((tag,start,i))
                start=None
    return sorted(result,key=lambda e:(e[1],e[0]))


def demo(cycles=42):
    out=[]
    for k in range(cycles*SAMPLES):
        t=k/RATE
        a=2*math.pi*HZ*t
        cy=k//SAMPLES
        depth=.65 if 8<=cy<17 else 1.0
        fifth=.12 if 25<=cy<32 else 0.0
        out.append((t,math.sqrt(2)*BASE*(depth*math.cos(a)+fifth*math.cos(5*a)),
                    math.sqrt(2)*BASE*math.cos(a-2*math.pi/3),
                    math.sqrt(2)*BASE*math.cos(a+2*math.pi/3)))
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture",type=Path,nargs="?",help="CSV: t_s,a_v,b_v,c_v; omit for fixture")
    p.add_argument("--output",type=Path,default=Path("metrics.csv"))
    args=p.parse_args()
    try:
        if args.capture:
            with args.capture.open(newline="",encoding="utf-8-sig") as f:
                data=[tuple(float(r[k]) for k in ("t_s","a_v","b_v","c_v")) for r in csv.DictReader(f)]
        else:
            data=demo()
        report=analyze(data)
        with args.output.open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=tuple(report[0]));w.writeheader();w.writerows(report)
    except (OSError,ValueError,KeyError,TypeError) as e:
        p.error(str(e))
    for tag,start,end in events(report):
        print(f"{tag:12} [{start:02}, {end:02})   {1000*(end-start)/HZ:.1f} ms")


if __name__=="__main__":
    main()
