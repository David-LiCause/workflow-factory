"""Tests for utils/metrics/readme.py, and that every README's targets can be read."""

import pytest

from utils.folders import ROOT, targets
from utils.metrics.readme import Metric, lower_is_better, read_section

README = """# x

## Evals

**Planned:** a dataset.

| Level | Protection |
| --- | --- |
| Easy | None |

| Metric | What it measures | Target |
| --- | --- | --- |
| `Correct` | Right answers | 90% |
| `cost_usd`, easy | Cost | None, reported only |

## Cost metrics

**Not applicable:** it is
free.

More.

## Limitations
"""


def test_reads_the_metrics_table() -> None:
    section = read_section(README, "Evals")
    assert section.metrics == [
        Metric("Correct", "Right answers", "90%"),
        Metric("cost_usd, easy", "Cost", "None, reported only"),
    ]
    assert section.not_applicable is None


def test_reads_why_a_section_does_not_apply() -> None:
    section = read_section(README, "Cost metrics")
    assert (section.metrics, section.not_applicable) == ([], "it is free.")
    assert read_section(README, "Nope").not_applicable is None


def test_reads_what_is_disabled() -> None:
    part = read_section("## A\n\n- **Works:** yes.\n\n**Disabled for now:** one\ntest.\n", "A")
    assert (part.disabled, part.all_disabled) == ("one test.", False)
    whole = read_section("## A\n\n**Disabled for now:** no key.\n\n- **Works:** yes.\n", "A")
    assert (whole.disabled, whole.all_disabled) == ("no key.", True)


def test_readmes_say_which_integration_tests_are_disabled() -> None:
    for folder in targets(ROOT):
        section = read_section((folder / "README.md").read_text(), "Integration tests")
        files = (folder / "tests/integration").glob("test_*.py")
        skipped = any("Disabled for now:" in file.read_text() for file in files)
        assert skipped == (section.disabled is not None), folder.name


@pytest.mark.parametrize(
    ("text", "number"), [("90%", 0.9), ("$0.05", 0.05), ("30 s", 30), ("30", 30), ("TBD", None)]
)
def test_targets(text: str, number: float | None) -> None:
    assert Metric("x", "", text).target == number


def test_lower_is_better_for_cost_and_time() -> None:
    assert lower_is_better("cost_usd, easy") and lower_is_better("duration_s")
    assert not lower_is_better("Correct")


def test_every_target_in_the_repo_is_readable() -> None:
    for folder in targets(ROOT):
        readme = (folder / "README.md").read_text()
        for heading in ("Evals", "Cost metrics"):
            for m in read_section(readme, heading).metrics:
                known = m.target is not None or m.target_text.startswith(("TBD", "None"))
                assert known, f"{folder.name}: can't read the target of {m.name}: {m.target_text}"
