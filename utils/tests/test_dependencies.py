"""Tests for utils/metrics/dependencies.py: finding what a workflow is built from."""

from pathlib import Path

from utils.metrics.dependencies import used_by


def write(root: Path, files: dict[str, str]) -> None:
    for path, text in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text)


def test_includes_what_its_components_use(tmp_path: Path) -> None:
    write(
        tmp_path,
        {
            "workflows/news/src/news/nodes.py": (
                "from components.scraper import scrape\n"
                "from components.metrics import Metrics\n"
                "def node():\n    from clients import storage\n"
            ),
            "workflows/news/tests/test_nodes.py": "import clients.unused\n",
            "components/metrics.py": "",
            "components/scraper/README.md": "",
            "components/scraper/scraper.py": (
                "from clients.llm.types import Reply\nfrom components.scraper import x\n"
            ),
            "clients/llm/README.md": "",
            "clients/llm/llm.py": "import os\n",
            "clients/storage/README.md": "",
            "clients/unused/README.md": "",
        },
    )
    assert used_by(tmp_path, "workflows/news") == [
        "clients/llm",
        "clients/storage",
        "components/scraper",
    ]
    assert used_by(tmp_path, "clients/llm") == []
