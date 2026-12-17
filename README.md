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

## Off-nominal frequency: 312 synthetic windows

![Frequency sweep showing apparent THD away from 60 Hz](frequency-sweep.svg)

The monitor processes exactly 64 samples at 3840 samples/s per window. This experiment leaves that window and the analyzer unchanged. It steps the actual frequency from 57 to 63 Hz in 0.5 Hz increments, rotates the initial phase 12 ways, and repeats with and without a known 12% fifth harmonic. Both inputs are balanced by construction.

| Clean input frequency | Reported phase-A THD across the sampled starts | Windows with the harmonic flag (any phase) |
| --- | --- | --- |
| 57 Hz | 3.87–8.58% | 12/12 |
| 59 Hz | 1.23–2.98% | 0/12 |
| 60 Hz | 0.00% | 0/12 |
| 61 Hz | 1.24–3.09% | 0/12 |
| 63 Hz | 3.97–9.51% | 12/12 |

At 57 Hz the clean input also reported about **2.57% negative sequence**, even though its true negative sequence is zero. Conversely, a true 12% fifth harmonic at 63 Hz read **11.47–15.36%** as the window start varied. A fixed nominal-cycle DFT is not synchronized to these waveforms: some fundamental energy leaks into other bins and its phase estimates pick up a spurious negative-sequence component.

These are **per-window** flags from independent starts, not consecutive event detections or field validation. The chart shows sampled min/max, not a continuous envelope. This experiment does not change analyzer settings or recommend any protection thresholds.

Run `python frequency_sweep.py --check` to reproduce and check the [CSV](frequency-sweep.csv) and figure. Run `python verify.py` to rerun the tests and reproduce the original benchmark.
