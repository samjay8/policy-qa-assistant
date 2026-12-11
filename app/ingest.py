"""Load the policy files and split them into one chunk per top-level section."""

import re
from dataclasses import dataclass
from pathlib import Path

from app.config import POLICIES_DIR

TITLE_PATTERN = re.compile(r"^# (.+)$", re.MULTILINE)  # "# Sick Leave Policy"
SECTION_PATTERN = re.compile(r"^## (\d+)\. (.+)$", re.MULTILINE)  # "## 3. Medical certificate"


@dataclass(frozen=True)
class Section:
    doc_id: str  # file name without .md
    number: str  # "3" (a string, as the API contract requires)
    title: str  # document title
    heading: str  # section heading, without the number
    body: str  # the section's text, exactly as written in the file

    @property
    def search_text(self) -> str:
        """What the search sees. The titles add context the body may not mention."""
        return f"{self.title}\n{self.heading}\n{self.body}"


def parse_policy(path: Path) -> list[Section]:
    text = path.read_text(encoding="utf-8")
    title = TITLE_PATTERN.search(text)
    headings = list(SECTION_PATTERN.finditer(text))
    if title is None or not headings:
        raise ValueError(f"{path.name}: expected a '# Title' and '## N.' sections")

    sections = []
    for i, heading in enumerate(headings):
        # A section runs from the end of its heading to the start of the next one.
        end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
        sections.append(
            Section(
                doc_id=path.stem,
                number=heading.group(1),
                title=title.group(1).strip(),
                heading=heading.group(2).strip(),
                body=text[heading.end() : end].strip(),
            )
        )
    return sections


def load_sections(directory: Path = POLICIES_DIR) -> list[Section]:
    paths = sorted(directory.glob("*.md"))
    if not paths:
        raise FileNotFoundError(f"No policy files found in {directory}")
    return [section for path in paths for section in parse_policy(path)]


if __name__ == "__main__":
    # Quick check: python -m app.ingest
    sections = load_sections()
    counts: dict[str, int] = {}
    for section in sections:
        counts[section.doc_id] = counts.get(section.doc_id, 0) + 1
    for doc_id, count in counts.items():
        print(f"{count}  {doc_id}")
    print(f"\n{len(sections)} sections from {len(counts)} documents")

    example = next(s for s in sections if s.doc_id.startswith("02_") and s.number == "3")
    print(f"\n--- Example: {example.doc_id} section {example.number} ---")
    print(example.search_text)
