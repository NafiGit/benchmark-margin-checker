#!/usr/bin/env python3
"""Is a claimed benchmark win bigger than sampling noise, and what does it cost in GB?"""
import argparse
import math
import sys

# Published table values, not a local run.
PRESETS = {
    "default": {
        "name_a": "Marlin-4B (k=8, BF16 score)", "score_a": 66.0, "size_a": 2.6, "toks_a": 114.9,
        "name_b": "Devstral Small 2 24B", "score_b": 65.1, "size_b": 14.3, "toks_b": 0.0,
    },
    "drop-in": {
        "name_a": "Marlin-4B (k=1 drop-in)", "score_a": 64.8, "size_a": 2.6, "toks_a": 0.0,
        "name_b": "Devstral Small 2 24B", "score_b": 65.1, "size_b": 14.3, "toks_b": 0.0,
    },
}
DEFAULT_N = 198


def _check_score(score):
    if not (math.isfinite(score) and 0 <= score <= 100):
        raise ValueError(f"score must be between 0 and 100, got {score}")


def _check_size(size_gb):
    if not (math.isfinite(size_gb) and size_gb > 0):
        raise ValueError(f"size must be greater than 0 GB, got {size_gb}")


def _check_n(n):
    if not n > 0:
        raise ValueError(f"n must be greater than 0, got {n}")


def _check_toks(toks):
    if not (math.isfinite(toks) and toks >= 0):
        raise ValueError(f"tok/s must be 0 (unknown) or positive, got {toks}")


def margin(score_a, score_b):
    """Score of A minus score of B, in points."""
    _check_score(score_a)
    _check_score(score_b)
    return score_a - score_b


def ci_half_width(score, n):
    """Approximate 95% CI half-width in points for one proportion (normal approximation)."""
    _check_score(score)
    _check_n(n)
    p = score / 100
    return 1.96 * math.sqrt(p * (1 - p) / n) * 100


def score_per_gb(score, size_gb):
    _check_score(score)
    _check_size(size_gb)
    return score / size_gb


def size_ratio(size_a, size_b):
    """How many times larger B is than A."""
    _check_size(size_a)
    _check_size(size_b)
    return size_b / size_a


def bandwidth_gbs(size_gb, toks):
    """Implied GB/s if every token reads the full weights. None if tok/s is unknown (0)."""
    _check_size(size_gb)
    _check_toks(toks)
    return size_gb * toks if toks > 0 else None


def verdict(diff, half_width):
    if abs(diff) <= half_width:
        return "WITHIN NOISE: the margin fits inside the 95% CI half-width."
    leader = "A" if diff > 0 else "B"
    return f"OUTSIDE NOISE: {leader} leads by more than the 95% CI half-width."


def report(name_a, score_a, size_a, toks_a, name_b, score_b, size_b, toks_b, n):
    """Validate all inputs and return the text report."""
    _check_toks(toks_b)
    diff = margin(score_a, score_b)
    half = ci_half_width(score_a, n)
    bandwidth = bandwidth_gbs(size_a, toks_a)
    lines = [
        f"A: {name_a}: score {score_a:g}, {size_a:g} GB",
        f"B: {name_b}: score {score_b:g}, {size_b:g} GB",
        "",
        f"Margin (A - B):            {diff:+.2f} points",
        f"95% CI half-width (A):     +/- {half:.2f} points (n={n})",
        f"Verdict: {verdict(diff, half)}",
        "",
        f"Score per GB, A:           {score_per_gb(score_a, size_a):.2f}",
        f"Score per GB, B:           {score_per_gb(score_b, size_b):.2f}",
        f"Size ratio (B / A):        {size_ratio(size_a, size_b):.2f}x",
    ]
    if bandwidth is None:
        lines.append("Implied bandwidth, A:      unknown (no tok/s given)")
    else:
        lines.append(
            f"Implied bandwidth, A:      {bandwidth:.1f} GB/s "
            "(upper-bound style estimate, assumes full weights read per token)"
        )
    return "\n".join(lines)


def build_parser():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Preset numbers are published table values, not a local run. "
               "Flags override the chosen preset.",
    )
    parser.add_argument("--preset", choices=sorted(PRESETS), default="default")
    for side in ("a", "b"):
        parser.add_argument(f"--name-{side}")
        parser.add_argument(f"--score-{side}", type=float, help="score, 0 to 100")
        parser.add_argument(f"--size-{side}", type=float, help="size in GB")
        parser.add_argument(f"--toks-{side}", type=float, help="tokens per second, 0 = unknown")
    parser.add_argument("--n", type=int, default=DEFAULT_N, help="questions per exam (default 198)")
    return parser


def main(argv=None):
    args = vars(build_parser().parse_args(argv))
    values = dict(PRESETS[args.pop("preset")])
    values.update({key: value for key, value in args.items() if value is not None})
    try:
        print(report(**values))
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
