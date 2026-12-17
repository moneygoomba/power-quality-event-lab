# Power Quality Event Lab

A 60 Hz, three-phase voltage monitor that distinguishes an RMS sag from a harmonic burst. The sample capture is synthetic; it uses 277 V phase-to-neutral base voltage and no field records.

![RMS trace of a phase A sag and later harmonic window](benchmark.svg)

| Fixture event | Detected window | Measured result |
| --- | --- | --- |
| Phase A sag | Cycles 8–16 | 0.650 pu RMS, 150 ms |
| Negative-sequence voltage | Cycles 8–16 | 13.21% of positive sequence |
| Fifth-harmonic burst | Cycles 25–31 | 12.00% phase A THD, 116.7 ms |

The second event hardly moves RMS. That's why the monitor keeps RMS, harmonic distortion and symmetrical components separate rather than trying to catch everything with one voltage threshold.

~~~sh
python power_quality.py --output sample-metrics.csv
python plot_results.py
python -m unittest -v
~~~

The monitor uses a one-cycle rectangular window, fixed-bin RMS phasors, Fortescue components, and 2nd through 15th harmonics for THD. The event report requires at least two consecutive flagged windows. A gap in the 3840 Hz input is rejected rather than silently interpolated. Input CSV headers: `t_s,a_v,b_v,c_v`.

This is a teaching implementation, not a standards-compliant analyzer. The fixed DFT bins are sensitive to off-nominal frequency and one-cycle windows smear events that begin mid-cycle. Thresholds in the code are demo settings, not protection settings.

## Check the committed benchmark

Run `python verify.py` to execute the tests, regenerate the CSV and figure in a temporary directory, and compare them with the committed artifacts. No dependencies beyond Python 3.13, and it doesn't modify the checkout.
