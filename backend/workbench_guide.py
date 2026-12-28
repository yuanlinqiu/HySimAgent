"""Offline workbench guides served from the current source checkout."""
from html import escape
from pathlib import Path
import posixpath
import re
from urllib.parse import unquote, urlsplit


TOPICS = {
    "first-run": ("First-time setup", "docs/setup/FIRST_RUN.md"),
    "connections": ("Model and CLI setup", "docs/configuration/harness.md"),
    "blumenau": ("BLUMENAU case study", "examples/blumenau/README.md"),
    "workbench": ("Using the workbench", "frontend/README.md"),
    "results": ("Results and evaluation", "docs/results-analysis.md"),
}
PAGES = {
    **TOPICS,
    "installation": ("Installation", "docs/setup/bootstrap.md"),
    "local-inputs": ("Local inputs", "docs/setup/local-inputs.md"),
    "registration": ("Basin configuration", "docs/configuration/basins.md"),
    "modeling": ("Modeling workflow", "docs/orchestration/WORKBENCH.md"),
    "harness": ("Assistant connections", "docs/orchestration/HARNESS.md"),
    "weather": ("Weather preparation", "preprocessing/met_forcing_prep/README.md"),
    "case-data": ("BLUMENAU data access", "examples/blumenau/DATA.md"),
    "case-verification": ("BLUMENAU verification", "examples/blumenau/VERIFICATION.md"),
    "case-reference": ("BLUMENAU reference outputs", "examples/blumenau/reference/README.md"),
    "case-historical": ("BLUMENAU historical analysis", "examples/blumenau/historical/README.md"),
    "case-full": ("BLUMENAU extended workflow", "examples/blumenau/FULL_MODELING.md"),
    "calibration": ("Calibration guide", "docs/calibration/README.md"),
}
TOPIC_BY_PATH = {path: topic for topic, (_, path) in PAGES.items()}
INLINE = re.compile(r"`([^`\n]+)`|!?\[([^\]\n]+)\]\(([^()\s]+)\)|\*\*([^*\n]+)\*\*")
FENCE = re.compile(r"^(?:`{3,}|~{3,})")
HEADER = re.compile(r"^(#{1,6})\s+(.+)")
LIST_ITEM = re.compile(r"^\s*(\d+\.|[-*])\s+(.+)")
TABLE_RULE = re.compile(r"^\s*\|(?:\s*:?-{3,}:?\s*\|)+\s*$")


def guide_index():
    return {"topics": [{"id": key, "title": title} for key, (title, _) in TOPICS.items()]}


def _link(label, target, source):
    if "\\" in target:
        return label
    try:
        url = urlsplit(target)
    except ValueError:
        return label
    if url.scheme in ("https", "http") and url.netloc and not url.username and not url.password:
        return f'<a href="{escape(target, quote=True)}" target="_blank" rel="noopener noreferrer">{label}</a>'
    if url.scheme or url.netloc or url.query:
        return label
    path = posixpath.normpath(posixpath.join(posixpath.dirname(source), unquote(url.path))) if url.path else source
    topic = TOPIC_BY_PATH.get(path)
    if topic is None:
        # Print the checkout location of ancillary files without serving their contents.
        return f'{label} (<code>{escape(path)}</code>)'
    anchor = escape(unquote(url.fragment), quote=True)
    return f'<a href="#guide-{topic}" data-guide-topic="{topic}" data-guide-anchor="{anchor}">{label}</a>'


def _inline(line, source):
    pieces = []
    pos = 0
    for m in INLINE.finditer(line):
        pieces.append(escape(line[pos:m.start()]))
        code, label, target, bold = m.groups()
        if code is not None:
            pieces.append(f"<code>{escape(code)}</code>")
        elif label is not None:
            pieces.append(_link(escape(label.strip("`")), target, source))
        else:
            pieces.append(f"<strong>{escape(bold)}</strong>")
        pos = m.end()
    pieces.append(escape(line[pos:]))
    return "".join(pieces)


def _table_row(line, tag, source):
    cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
    values = [_inline(cell.strip().replace(r"\|", "|"), source) for cell in cells]
    return "<tr>" + "".join(f"<{tag}>{value}</{tag}>" for value in values) + "</tr>"


def _render(text, source):
    # Only repository-authored prose constructs produce markup. All source text is escaped.
    lines = text.splitlines()
    blocks = []
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip():
            continue
        fence = FENCE.match(line)
        heading = HEADER.match(line)
        item = LIST_ITEM.match(line)
        if fence:
            start = i
            mark = fence[0]
            while i < len(lines):
                closing = lines[i].strip()
                if closing.startswith(mark) and not closing.strip(mark[0]):
                    break
                i += 1
            blocks.append("<pre><code>" + escape("\n".join(lines[start:i])) + "</code></pre>")
            i += 1
        elif heading:
            level, title = len(heading[1]), heading[2].strip()
            slug = re.sub(r"[^\w\s-]", "", title.lower()).replace(" ", "-")
            blocks.append(f'<h{level} id="guide-heading-{escape(slug)}">{_inline(title, source)}</h{level}>')
        elif line.startswith("|") and i < len(lines) and TABLE_RULE.fullmatch(lines[i]):
            blocks.append("<table><thead>" + _table_row(line, "th", source) + "</thead><tbody>")
            i += 1
            while i < len(lines) and lines[i].startswith("|"):
                blocks.append(_table_row(lines[i], "td", source))
                i += 1
            blocks.append("</tbody></table>")
        elif item:
            ordered = item[1].endswith(".")
            tag = "ol" if ordered else "ul"
            start = f' start="{int(item[1][:-1])}"' if ordered else ""
            blocks.append(f"<{tag}{start}>")
            while item:
                blocks.append(f"<li>{_inline(item[2], source)}</li>")
                item = LIST_ITEM.match(lines[i]) if i < len(lines) else None
                if not item or item[1].endswith(".") != ordered:
                    break
                i += 1
            blocks.append(f"</{tag}>")
        elif line.startswith("> "):
            blocks.append(f"<blockquote>{_inline(line[2:], source)}</blockquote>")
        else:
            para = [line.strip()]
            while i < len(lines) and lines[i].strip() and not (
                FENCE.match(lines[i]) or HEADER.match(lines[i]) or LIST_ITEM.match(lines[i])
                or lines[i].startswith(("|", "> "))
            ):
                para.append(lines[i].strip())
                i += 1
            blocks.append(f"<p>{_inline(' '.join(para), source)}</p>")
    return "\n".join(blocks)


def read_guide(project_root, topic_id):
    title, source = PAGES[topic_id]
    path = Path(project_root).resolve() / source
    if path.resolve() != path or not path.is_file():
        raise FileNotFoundError("The installed guide is unavailable")
    return {"id": topic_id, "title": title, "source": source, "html": _render(path.read_text(encoding="utf-8"), source)}
