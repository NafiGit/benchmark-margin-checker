# benchmark-margin-checker

Checks whether a claimed benchmark win is bigger than sampling noise, and what it costs in gigabytes.

## Why

Benchmark headlines often mix three things: the precision the score was measured at, the size of the file you would download, and the number of questions behind the score. A lead of under one point on a 198 question exam says very little by itself, while a several-fold difference in file size is concrete. This tool puts those numbers side by side.

## What it computes

| Output | Formula |
| --- | --- |
| Margin | score A minus score B, in points |
| 95% CI half-width | `1.96 * sqrt(p(1-p)/n) * 100`, with p = score A / 100 |
| Verdict | within noise if the absolute margin is no larger than the half-width |
| Score per GB | score / size, for both models |
| Size ratio | size B / size A |
| Implied bandwidth (A) | size A (GB) * tok/s A, in GB/s |

## CLI

Python 3, standard library only.

```sh
python3 checker.py                      # k=8 preset
python3 checker.py --preset drop-in     # k=1 preset
python3 checker.py --score-a 72 --n 500 # override any value of a preset
```

Flags: `--preset {default,drop-in}`, `--name-a`, `--name-b`, `--score-a`, `--score-b`, `--size-a`, `--size-b`, `--toks-a`, `--toks-b` (0 means unknown), `--n` (default 198).

Scores must be 0 to 100, sizes and n must be greater than 0, and tok/s cannot be negative. Invalid input prints an error and exits with code 2.

## HTML

Open `index.html` in a browser (a `file://` path works). Edit either model or n and the results update as you type. Two buttons reload the presets.

## Presets

Preset numbers are published table values, not a local run.

| Preset | Model A | Model B |
| --- | --- | --- |
| `default` | Marlin-4B (k=8, BF16 score): 66.0, 2.6 GB, 114.9 tok/s | Devstral Small 2 24B: 65.1, 14.3 GB, tok/s unknown |
| `drop-in` | Marlin-4B (k=1 drop-in): 64.8, 2.6 GB, tok/s unknown | Devstral Small 2 24B: 65.1, 14.3 GB, tok/s unknown |

In the default preset Model A leads by 0.9 points against a half-width of about 6.6. In the drop-in preset it trails by 0.3 points. Both are within noise.

## Limits

- The CI is a rough single-proportion normal approximation using score A only. It is not a paired test and ignores the uncertainty in score B. It is weak for small n or scores near 0 or 100.
- "Within noise" means this check cannot separate the two scores. It does not show the models are equal.
- The bandwidth figure assumes the full weights are read once per token. It is an upper-bound style estimate, not a measurement.
- Score, size and speed may come from different precisions. The default preset labels its score as BF16, but 2.6 GB is too small for 4 billion parameters stored in BF16 (about 8 GB). Check the source table before treating them as one configuration.

## Tests

```sh
python3 -m unittest -v test_checker.py
```

## Screenshots

Preset numbers are published table values, not a local run.

![Checker with the k=8 preset: Marlin-4B 66.0 at 2.6 GB against Devstral Small 2 24B at 65.1 and 14.3 GB, margin +0.90 points, verdict within noise](shot-k8.png)

![Checker with the drop-in k=1 preset: Marlin-4B 64.8 against Devstral Small 2 24B at 65.1, margin -0.30 points, verdict within noise](shot-dropin.png)
