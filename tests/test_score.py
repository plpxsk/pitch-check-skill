"""Regression tests for scripts/score.py. Run with `make test`. Not packaged into the skill."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS = os.path.join(os.path.dirname(__file__), "..", "pitch-check", "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.dirname(__file__))
import score  # noqa: E402
import report  # noqa: E402
import citations  # noqa: E402
from config import DIMENSIONS  # noqa: E402

TODAY = "2026-11-11"


def pitch(pid="A", levels=(3, 2, 3, 2, 2, 1, 0), **kw):
    def dim(s):
        return {"score": s, "short_reason": "four word note here", "rationale": "r",
                "citations": [{"source": "pitch", "locator": "p1", "excerpt": "x"}] if s else [],
                "missing_link": "" if s == 3 else "gap"}
    d = {"pitch_id": pid, "is_stock_pitch": True, "direction": "long", "readability": "good",
         "pitch_date": "2026-10-01", "disclosure": "", "exhibits_unread": [],
         "stated_market_cap": {"stated": True, "text": "$500m", "currency": "USD",
                               "amount_millions": 500, "locator": "p1"},
         "author_timeline": {"horizon": "", "target_return": "", "milestones": [], "locators": []},
         "scores": {k: dim(s) for k, s in zip(DIMENSIONS, levels)}, "top_gaps": []}
    d.update(kw)
    return d


class Assess(unittest.TestCase):
    def test_counts_and_summary(self):
        c = score.assess(pitch())
        self.assertEqual(c["counts"], {3: 2, 2: 3, 1: 1, 0: 1})
        self.assertEqual(score.report.summary(c), "2 Complete, 3 Partial, 1 Mentioned, 1 Missing")
        self.assertEqual(score.report.summary(score.assess(pitch(levels=(3,) * 7))), "7 Complete")

    def test_order(self):
        rs = [{"data": pitch(p, levels=lv), "calc": score.assess(pitch(p, levels=lv))}
              for p, lv in (("low", (1,) * 7), ("hi", (3, 3, 2, 0, 0, 0, 0)), ("mid", (3, 2, 2, 2, 0, 0, 0)))]
        rs.append({"data": pitch("x", direction="short"), "calc": score.assess(pitch("x", direction="short"))})
        self.assertEqual([r["data"]["pitch_id"] for r in sorted(rs, key=score.order_key)],
                         ["hi", "mid", "low", "x"])

    def test_not_checked_reasons(self):
        self.assertEqual(score.assess(pitch(direction="short"))["reason"], "short_selling")
        self.assertEqual(score.assess(pitch(is_stock_pitch=False))["reason"], "not_stock_pitch")
        self.assertEqual(score.assess(pitch(readability="unreadable"))["reason"], "unreadable")


class Validate(unittest.TestCase):
    def errors(self, d):
        return score.validate(d)[0]

    def test_valid(self):
        self.assertEqual(self.errors(pitch()), [])

    def test_malformed(self):
        for change in ({"direction": "up"}, {"exhibits_unread": "Exhibit 1"}, {"disclosure": None},
                       {"stated_market_cap": {"stated": "yes", "amount_millions": 5}},
                       {"stated_market_cap": {"stated": True, "currency": "USD", "amount_millions": "500"}}):
            self.assertTrue(self.errors(pitch(**change)), change)
        d = pitch()
        d["scores"]["evidence"]["score"] = 4
        self.assertTrue(self.errors(d))
        d = pitch()
        d["scores"]["evidence"]["citations"] = []
        self.assertTrue(self.errors(d))

    def test_pitch_id_is_a_safe_file_name(self):
        for bad in ("../x", "a/b", "", " ", ".hidden", "a b"):
            self.assertTrue(self.errors(pitch(pitch_id=bad)), bad)
        self.assertEqual(self.errors(pitch(pitch_id="ACME-2026-11.v2")), [])

    def test_schema_shapes(self):  # cases from review: these used to crash or pass silently
        self.assertTrue(self.errors(pitch(pitch_id=["X"])))
        self.assertTrue(self.errors(pitch(author_timeline={})))
        d = pitch()
        d["author_timeline"]["locators"] = 5
        self.assertTrue(self.errors(d))
        d = pitch()
        del d["scores"]["evidence"]["citations"][0]["locator"]
        self.assertTrue(self.errors(d))


class Citations(unittest.TestCase):
    text = "We expect revenue to grow 20% a year, driven by the new plant opening in 2027."

    def test_fuzzy_match(self):
        self.assertTrue(citations.found("Revenue to grow 20%  a year,\ndriven by the new plant", self.text))
        self.assertTrue(citations.found("revenue to grow 20% a year driven by new plant opening", self.text))  # dropped word
        self.assertFalse(citations.found("margins will double by 2028 on pricing power", self.text))

    def test_unmatched_lists_only_the_misses(self):
        d = pitch()
        d["scores"]["evidence"]["citations"][0]["excerpt"] = "margins will double by 2028"
        for k in DIMENSIONS:
            for c in d["scores"][k]["citations"]:
                if c["excerpt"] == "x":
                    c["excerpt"] = "new plant opening in 2027"
        self.assertEqual(citations.unmatched(d, self.text), ["margins will double by 2028"])


class Report(unittest.TestCase):
    def test_pitch_text_cannot_inject_markdown(self):
        evil = "a\n# Heading [link](http://x) <img src=x> `code` | cell"
        d = pitch(disclosure=evil)
        d["scores"]["evidence"]["rationale"] = evil
        d["scores"]["evidence"]["citations"][0]["excerpt"] = evil
        r = {"data": d, "calc": score.assess(d), "dates": score.assess_date(d, TODAY), "warnings": []}
        out = report.render_pitch(r, True)
        for raw in ("\n# Heading", " [link]", " <img", " `code`"):  # unescaped forms
            self.assertNotIn(raw, out)
        self.assertIn("\\[link\\]", out)


class CapAndDate(unittest.TestCase):
    def test_cap_shown_only_as_stated(self):
        cap = {"stated": True, "text": "£593m", "currency": "GBP", "amount_millions": 593, "locator": "p1"}
        self.assertEqual(report.cap_line(pitch(stated_market_cap=cap)), "Market cap (as stated in the pitch): £593m.")
        cap = {"stated": False, "text": "", "currency": "", "amount_millions": None, "locator": ""}
        self.assertEqual(report.cap_line(pitch(stated_market_cap=cap)), "")

    def test_dates(self):
        flag = lambda v: score.assess_date(pitch(pitch_date=v), TODAY)["flag"]
        self.assertEqual(flag("2026-10-01"), "ok")
        self.assertEqual(flag("2025-01-01"), "stale")
        self.assertEqual(flag("2027-01-01"), "future")
        self.assertEqual(flag(""), "missing")
        self.assertEqual(flag("March 2026"), "missing")


class Batch(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def write(self, name, data):
        path = os.path.join(self.dir.name, name)
        with open(path, "w") as f:
            f.write(data if isinstance(data, str) else json.dumps(data))
        return path

    def test_partial_batch(self):
        a = pitch("A")
        a["top_gaps"] = [{"dimension": "downside", "gap": "no failure case", "analyst_question": "What breaks it?"}]
        files = [self.write("a.json", a), self.write("b.json", "{not json"),
                 self.write("c.json", pitch("C")), self.write("c2.json", pitch("C")),
                 self.write("d.json", pitch("D", direction="up"))]
        out = self.dir.name
        with contextlib.redirect_stdout(io.StringIO()):
            results, failed, md = score.run(files + ["--date", TODAY, "--out", out])
        self.assertEqual([r["data"]["pitch_id"] for r in results], ["A"])
        self.assertEqual(len(failed), 4)  # bad JSON, both duplicates, invalid direction
        self.assertIn("Could not score", md)
        with open(os.path.join(out, "report.json")) as f:
            payload = json.load(f)
        with open(os.path.join(out, "A.md")) as f:
            full = f.read()
        self.assertLess(full.index("**Citations**"), full.index("**Questions for the author**"))
        self.assertFalse(os.path.exists(os.path.join(out, "report-detail.md")))
        for word in ("A.md", "Ask for", "Questions for the author"):
            self.assertNotIn(word, md)
        self.assertNotIn("**Citations**", md)
        for word in ("ADVANCE", "DEPRIORITIZE", "(core)"):
            self.assertNotIn(word, md)
        self.assertEqual((payload["status"], len(payload["failed"])), ("partial", 4))
        proc = subprocess.run([sys.executable, os.path.join(SCRIPTS, "score.py"), *files],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)

    def test_unexpected_error_isolated(self):
        files = [self.write("a.json", pitch("A")), self.write("b.json", pitch("B"))]
        real = score.report.render_pitch

        def boom(r, *a):
            if r["data"]["pitch_id"] == "B":
                raise TypeError("bad field")
            return real(r, *a)
        out = self.dir.name
        with mock.patch.object(score.report, "render_pitch", boom), \
                contextlib.redirect_stdout(io.StringIO()):
            results, failed, _ = score.run(files + ["--out", out])
        self.assertEqual([r["data"]["pitch_id"] for r in results], ["A"])
        self.assertIn("unexpected error", failed[0]["error"])
        with open(os.path.join(out, "report.json")) as f:
            self.assertIn("--out", json.load(f)["command"])


if __name__ == "__main__":
    unittest.main()
