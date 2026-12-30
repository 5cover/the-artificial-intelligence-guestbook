"""Check the invariant registry, its citations and the data model specifications.

Run with `uv run --locked python scripts/check_invariants.py`.

1. Every ID in the registry table is a capital I followed by a positive integer without leading zeros, and appears once.
2. Every invariant cited in a Python file under app/ or scripts/, or in a Markdown file under docs/ or at the repository root, is registered and not retired. A citation is the text "invariant" followed by a space and the ID. In a Python file, a test name also counts: "invariant_" followed by the lowercase ID.
3. Not checked: that each registered invariant is cited by a test. The check needs tests, which do not exist yet, so it is not implemented.
4. Every stored ref(...) in a Type cell of an object page, that is, not prefixed by derived, has a row in the references table with the same owner and field, and every row of that table names a field that its owner page defines.
5. On each object page with a state enum, no item of its Constraints list names one of the state values as a whole word, ignoring case. A hyphen belongs to the word, so awaiting-edit matches only as a whole token.
"""

import re
import sys
from pathlib import Path

from markdown_it import MarkdownIt

MARKDOWN = MarkdownIt("commonmark").enable("table")
REGISTRY = Path("docs/specs/invariants.md")
DATA_MODEL = Path("docs/specs/data-model.md")
PAGES = Path("docs/specs/data-model")
ID_FORM = re.compile(r"I[1-9][0-9]*")
CITATION = re.compile(r"invariant I([0-9]+)")
TEST_CITATION = re.compile(r"invariant_i([0-9]+)")
REFERENCE = re.compile(r"\bref\((\w+)")
ENUM = re.compile(r"enum\((.*)\)")


def parse(path):
    return MARKDOWN.parse(path.read_text(encoding="utf-8"))


def read_tables(tokens):
    tables = []
    section = ""
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            section = tokens[i + 1].content
        elif token.type == "table_open":
            rows = []
            tables.append((section, rows))
        elif token.type == "tr_open":
            rows.append((token.map[0] + 1, []))
        elif token.type == "inline" and tokens[i - 1].type in ("th_open", "td_open"):
            rows[-1][1].append(token.content.replace("`", "").strip())
    return tables


def check_registry(root):
    rel = REGISTRY.as_posix()
    findings = []
    ids = set()
    retired = set()
    for _, rows in read_tables(parse(root / REGISTRY)):
        header = rows[0][1]
        if "ID" not in header:
            continue
        id_col = header.index("ID")
        text_col = header.index("Invariant")
        for line, cells in rows[1:]:
            ident = cells[id_col]
            if not ID_FORM.fullmatch(ident):
                findings.append(f"{rel}: 1 line {line}: ID {ident!r} is malformed")
            if ident in ids:
                findings.append(f"{rel}: 1 line {line}: ID {ident} is duplicated")
            ids.add(ident)
            if cells[text_col].startswith("Retired"):
                retired.add(ident)
    return findings, ids, retired


def check_citations(root, ids, retired):
    findings = []
    sources = [
        (path, (CITATION, TEST_CITATION))
        for path in sorted(
            [*(root / "app").rglob("*.py"), *(root / "scripts").rglob("*.py")]
        )
    ]
    sources += [
        (path, (CITATION,))
        for path in sorted([*(root / "docs").rglob("*.md"), *root.glob("*.md")])
        if path != root / REGISTRY
    ]
    for path, patterns in sources:
        rel = path.relative_to(root).as_posix()
        for number, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            for pattern in patterns:
                for digits in pattern.findall(line):
                    ident = f"I{digits}"
                    if ident in retired:
                        findings.append(
                            f"{rel}: 2 line {number}: invariant {ident} is retired"
                        )
                    elif ident not in ids:
                        findings.append(
                            f"{rel}: 2 line {number}: invariant {ident} is not registered"
                        )
    return findings


def constraint_items(lines, tokens):
    items = []
    for i, token in enumerate(tokens):
        if token.type != "inline" or token.content != "Constraints:":
            continue
        opening = tokens[i + 2]
        if opening.type != "ordered_list_open":
            continue
        for item in tokens[i + 3 :]:
            if item.type == "ordered_list_close" and item.level == opening.level:
                break
            if item.type == "list_item_open" and item.level == opening.level + 1:
                start, end = item.map
                items.append("\n".join(lines[start:end]))
    return items


def read_pages(root):
    pages = {}
    for path in sorted((root / PAGES).glob("*.md")):
        tokens = parse(path)
        fields = {}
        for _, rows in read_tables(tokens):
            header = rows[0][1]
            if not {"Field", "Type", "Policy"} <= set(header):
                continue
            name_col = header.index("Field")
            type_col = header.index("Type")
            for _, cells in rows[1:]:
                fields[cells[name_col]] = cells[type_col]
        lines = path.read_text(encoding="utf-8").splitlines()
        pages[path.stem] = (path, fields, constraint_items(lines, tokens))
    return pages


def check_references(root, pages):
    rel = DATA_MODEL.as_posix()
    findings = []
    listed = set()
    for section, rows in read_tables(parse(root / DATA_MODEL)):
        if section != "References and deletion":
            continue
        header = rows[0][1]
        owner_col = header.index("Owner")
        field_col = header.index("Field")
        for line, cells in rows[1:]:
            owner, field = cells[owner_col], cells[field_col]
            listed.add((owner, field))
            if owner not in pages or field not in pages[owner][1]:
                findings.append(
                    f"{rel}: 4 line {line}: {owner}.{field} names no field on the {owner} page"
                )
    for stem, (path, fields, _) in pages.items():
        page = path.relative_to(root).as_posix()
        for field, type_text in fields.items():
            if type_text.startswith("derived "):
                continue
            for target in REFERENCE.findall(type_text):
                if (stem, field) not in listed:
                    findings.append(
                        f"{page}: 4 field {field} refers to {target} but has no row in the references table"
                    )
    return findings


def check_states(root, pages):
    findings = []
    for path, fields, items in pages.values():
        if "state" not in fields:
            continue
        values = [
            value.strip()
            for value in ENUM.fullmatch(fields["state"]).group(1).split(",")
        ]
        page = path.relative_to(root).as_posix()
        for number, item in enumerate(items, start=1):
            for value in values:
                if re.search(
                    rf"(?<![\w-]){re.escape(value)}(?![\w-])", item, re.IGNORECASE
                ):
                    findings.append(
                        f"{page}: 5 constraint {number} names the state value {value}"
                    )
    return findings


def run(root: Path) -> list[str]:
    findings, ids, retired = check_registry(root)
    findings += check_citations(root, ids, retired)
    pages = read_pages(root)
    findings += check_references(root, pages)
    findings += check_states(root, pages)
    return findings


def main() -> None:
    findings = run(Path(__file__).resolve().parents[1])
    for finding in findings:
        print(finding)
    sys.exit(1 if findings else 0)


if __name__ == "__main__":
    main()
