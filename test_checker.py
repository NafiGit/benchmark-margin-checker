import contextlib
import io
import unittest

import checker


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = checker.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class MathTests(unittest.TestCase):
    def test_margin(self):
        self.assertAlmostEqual(checker.margin(66.0, 65.1), 0.9)
        self.assertAlmostEqual(checker.margin(64.8, 65.1), -0.3)

    def test_ci_half_width(self):
        self.assertAlmostEqual(checker.ci_half_width(54, 198), 6.9, delta=0.05)

    def test_score_per_gb(self):
        self.assertAlmostEqual(checker.score_per_gb(66.0, 2.6), 25.3846, places=4)

    def test_size_ratio(self):
        self.assertAlmostEqual(checker.size_ratio(2.6, 14.3), 5.5)

    def test_bandwidth(self):
        self.assertAlmostEqual(checker.bandwidth_gbs(2.6, 114.9), 298.7, delta=0.05)
        self.assertIsNone(checker.bandwidth_gbs(2.6, 0))

    def test_verdict(self):
        self.assertIn("WITHIN", checker.verdict(0.9, 6.6))
        self.assertIn("WITHIN", checker.verdict(-0.3, 6.6))
        self.assertIn("A leads", checker.verdict(10, 6.6))
        self.assertIn("B leads", checker.verdict(-10, 6.6))


class ValidationTests(unittest.TestCase):
    def test_functions_raise(self):
        nan, inf = float("nan"), float("inf")
        cases = [
            (checker.margin, (-1, 50)),
            (checker.margin, (50, 101)),
            (checker.ci_half_width, (nan, 198)),
            (checker.ci_half_width, (50, 0)),
            (checker.score_per_gb, (50, 0)),
            (checker.size_ratio, (1, -2)),
            (checker.bandwidth_gbs, (inf, 1)),
            (checker.bandwidth_gbs, (1, -1)),
        ]
        for func, args in cases:
            with self.subTest(func=func.__name__, args=args):
                with self.assertRaises(ValueError):
                    func(*args)

    def test_cli_errors_exit_2(self):
        for argv in (["--score-a", "101"], ["--score-b", "-1"], ["--size-a", "0"],
                     ["--size-b", "-3"], ["--n", "0"], ["--toks-b", "-1"]):
            with self.subTest(argv=argv):
                code, out, err = run(*argv)
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn("error:", err)


class CliTests(unittest.TestCase):
    def test_default_preset(self):
        code, out, _ = run()
        self.assertEqual(code, 0)
        for text in ("+0.90 points", "+/- 6.60 points", "WITHIN NOISE", "5.50x", "298.7 GB/s"):
            self.assertIn(text, out)

    def test_drop_in_preset_and_override(self):
        code, out, _ = run("--preset", "drop-in")
        self.assertEqual(code, 0)
        self.assertIn("-0.30 points", out)
        self.assertIn("unknown", out)
        self.assertIn("+14.90 points", run("--preset", "drop-in", "--score-a", "80")[1])


if __name__ == "__main__":
    unittest.main()
