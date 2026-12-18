"""Build the offline edition with python -IB paper/build_html.py.

The input is this paper's Markdown. Tables follow their captions, figures
precede theirs, and the equations use the TeX commands in Appendix A.
"""

import base64
import re
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent


def math_symbol(part: str, tex: str) -> str:
    if part == r"\log":
        return '<mi mathvariant="normal">log</mi>'
    if part == "\\ ":
        return '<mspace width="0.3em"/>'
    if part.isalpha():
        return f"<mi>{part}</mi>"
    if part[0].isdigit():
        return f"<mn>{part.replace('{,}', ',')}</mn>"
    symbols = {r"\sum": "∑", r"\mid": "∣", r"\ldots": "…", r"\{": "{", r"\}": "}", "-": "−", "'": "′"}
    if part.startswith("\\") and part not in symbols:
        raise ValueError(f"Unknown symbol {part} in {tex}")
    return f"<mo>{escape(symbols.get(part, part))}</mo>"


def mathml(tex: str, *, display: bool = False) -> str:
    """Read grouped terms and attach each script to its preceding term."""
    tokens = iter(re.findall(r"\\(?:[a-z]+|.)|\d+(?:\{,\}\d{3})*(?:\.\d+)?|\S", tex))
    token = next(tokens, "")

    def take() -> str:
        nonlocal token
        current, token = token, next(tokens, "")
        if not current:
            raise ValueError(f"Incomplete formula: {tex}")
        return current

    def atom() -> str:
        part = take()
        if part == "{":
            group = row()
            if take() != "}":
                raise ValueError(f"Unclosed group in {tex}")
            return f"<mrow>{group}</mrow>"
        if part == r"\frac":
            return f"<mfrac>{atom()}{atom()}</mfrac>"
        return math_symbol(part, tex)

    def row() -> str:
        parts = []
        while token and token != "}":
            base = atom()
            sub = sup = ""
            if token == "_":
                take()
                sub = atom()
            if token == "^":
                take()
                sup = atom()
            if sub or sup:
                tag = "msubsup" if sub and sup else "msub" if sub else "msup"
                base = f"<{tag}>{base}{sub}{sup}</{tag}>"
            parts.append(base)
        return "".join(parts)

    body = row()
    if token:
        raise ValueError(f"Unexpected {token} in {tex}")
    mode = "block" if display else "inline"
    return f'<math xmlns="http://www.w3.org/1998/Math/MathML" display="{mode}">{body}</math>'


INLINE = re.compile(
    r"`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\{\{[^{}]+\}\}|\$[^$]+\$|\[[^]]+\]\(https://[^)]+\)"
)


def span(value: str) -> str:
    if value.startswith("`"):
        return f"<code>{escape(value[1:-1])}</code>"
    if value.startswith("**"):
        return f"<strong>{inline(value[2:-2])}</strong>"
    if value.startswith("*"):
        return f"<em>{inline(value[1:-1])}</em>"
    if value.startswith("{{"):
        return f'<mark class="open-field"><b>Open field</b> {escape(value, quote=False)}</mark>'
    if value.startswith("$"):
        return mathml(value[1:-1])
    label, url = value[1:-1].split("](", 1)
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def inline(text: str) -> str:
    parts = []
    start = 0
    for match in INLINE.finditer(text):
        parts.append(escape(text[start:match.start()], quote=False))
        parts.append(span(match[0]))
        start = match.end()
    parts.append(escape(text[start:], quote=False))
    return "".join(parts)


def caption(text: str, kind: str) -> tuple[str, str]:
    label, rest = text.split(". ", 1)
    if not re.fullmatch(rf"{kind} \w+", label):
        raise ValueError(f"Expected a {kind} caption, got {text[:50]}")
    return label.lower().replace(" ", "-"), f"<strong>{label}.</strong> {inline(rest)}"


def table(title: str, block: str) -> str:
    anchor, description = caption(title, "Table")
    headers, rules, *rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in block.splitlines()]
    if not all(re.fullmatch(r"---:?", rule) for rule in rules):
        raise ValueError(f"Invalid column rules in {title}")

    def cells(values: list[str], *, heading: bool = False) -> str:
        result = []
        for i, (value, rule) in enumerate(zip(values, rules, strict=True)):
            align = ' class="number"' if rule.endswith(":") else ""
            if heading or i == 0:
                scope = "col" if heading else "row"
                result.append(f'<th scope="{scope}"{align}>{inline(value)}</th>')
            else:
                result.append(f"<td{align}>{inline(value)}</td>")
        return "<tr>" + "".join(result) + "</tr>"

    body = "\n".join(cells(row) for row in rows)
    return f"""<div class="scroll" tabindex="0" role="region" aria-labelledby="{anchor}">
<table class="cols-{len(headers)}">
<caption id="{anchor}">{description}</caption>
<thead>{cells(headers, heading=True)}</thead>
<tbody>
{body}
</tbody>
</table>
</div>"""


def figure(image: str, title: str) -> str:
    anchor, description = caption(title, "Figure")
    match = re.fullmatch(r"!\[([^]]+)\]\((figures/[\w-]+\.png)\)", image)
    if not match:
        raise ValueError(f"Expected a local figure with alt text: {image}")
    data = base64.b64encode((HERE / match[2]).read_bytes()).decode("ascii")
    return f"""<figure id="{anchor}">
<img alt="{escape(match[1])}" src="data:image/png;base64,{data}" />
<figcaption>{description}</figcaption>
</figure>"""


def anchor_for(title: str) -> str:
    return re.sub(r"\W+", "-", title.lower()).strip("-")


def render(blocks: list[str]) -> str:
    output = []
    remaining = iter(blocks)
    section = ""
    for block in remaining:
        if heading := re.fullmatch(r"(#{2,5}) (.+)", block):
            tag, title = f"h{len(heading[1])}", heading[2]
            anchor = anchor_for(title)
            if tag == "h2":
                section = anchor
                arrow = "↓" if title == "Abstract" else "↑"
                output.append(f'<a class="back" href="#contents">Contents {arrow}</a>')
            else:
                # The results and Appendix A both use the heading "Other beginnings".
                anchor = f"{section}-{anchor}"
            output.append(f'<{tag} id="{anchor}">{inline(title)}</{tag}>')
        elif re.match(r"Table \w+\. ", block):
            output.append(table(block, next(remaining)))
        elif block.startswith("!["):
            output.append(figure(block, next(remaining)))
        elif block.startswith("```text\n") and block.endswith("\n```"):
            code = block.removeprefix("```text\n").removesuffix("\n```")
            output.append(f"<pre><code>{escape(code)}</code></pre>")
        elif block.startswith("- "):
            items = "".join(f"<li>{inline(line.removeprefix('- '))}</li>" for line in block.splitlines())
            output.append(f"<ul>{items}</ul>")
        elif block.startswith("$$") and block.endswith("$$"):
            output.append(f'<div class="equation">{mathml(block[2:-2], display=True)}</div>')
        elif block.startswith(("|", "#", "```")):
            raise ValueError(f"Unexpected block: {block[:50]}")
        else:
            output.append(f"<p>{inline(block)}</p>")
    return "\n".join(output)


def build() -> str:
    source = (HERE / "paper.md").read_text(encoding="utf-8")
    visible = re.sub(r"<!--.*?-->", "", source, flags=re.S)
    title, byline, *blocks = re.split(r"\n{2,}", visible.strip())
    title = escape(title.removeprefix("# "))
    sections = [b[3:] for b in blocks if b.startswith("## ")]
    links = "\n".join(f'<li><a href="#{anchor_for(s)}">{inline(s)}</a></li>' for s in sections)
    css = (HERE / "paper.css").read_text(encoding="utf-8")
    start = blocks.index("## " + sections[1])
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<meta name="referrer" content="no-referrer" />
<title>{title}</title>
<style>
{css}</style>
</head>
<body>
<main>
<header>
<h1>{title}</h1>
<p class="byline">{inline(byline)}</p>
{render(blocks[:start])}
</header>
<nav id="contents" aria-label="Table of contents">
<strong>Contents</strong>
<ul>
{links}
</ul>
</nav>
<div class="body">
{render(blocks[start:])}
<a class="back" href="#contents">Contents ↑</a>
</div>
</main>
</body>
</html>
"""


if __name__ == "__main__":
    (HERE / "paper.html").write_text(build(), encoding="utf-8", newline="\n")
