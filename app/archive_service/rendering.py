"""Render CommonMark without executable markup or remote images."""

from functools import cache
from html import escape
from html.parser import HTMLParser
from typing import Any

import nh3
from markdown_it import MarkdownIt

TAGS = {
    "p",
    "br",
    "hr",
    "em",
    "strong",
    "code",
    "pre",
    "blockquote",
    "ul",
    "ol",
    "li",
    "a",
    "div",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
}
ATTRIBUTES = {"a": {"href"}, "div": {"role", "aria-level"}}


@cache
def _renderer(heading_base: int) -> MarkdownIt:
    markdown = MarkdownIt("commonmark", {"html": False})
    markdown.validateLink = lambda url: url.lower().startswith(("http://", "https://"))  # type: ignore[method-assign]

    def heading_open(tokens: Any, index: int, options: Any, env: Any) -> str:
        level = int(tokens[index].tag[1]) + heading_base
        return (
            f"<h{level}>"
            if level <= 6
            else f'<div role="heading" aria-level="{level}">'
        )

    def heading_close(tokens: Any, index: int, options: Any, env: Any) -> str:
        level = int(tokens[index].tag[1]) + heading_base
        return f"</h{level}>" if level <= 6 else "</div>"

    def image(tokens: Any, index: int, options: Any, env: Any) -> str:
        text = markdown.renderer.renderInlineAsText(  # type: ignore[attr-defined]
            tokens[index].children, options, env
        )
        return escape(text)

    markdown.renderer.rules["heading_open"] = heading_open  # type: ignore[attr-defined]
    markdown.renderer.rules["heading_close"] = heading_close  # type: ignore[attr-defined]
    markdown.renderer.rules["image"] = image  # type: ignore[attr-defined]
    return markdown


def render_markdown(source: str, heading_base: int = 1) -> str:
    """Return sanitized HTML; no raw HTML, images or non-web link schemes survive."""
    if heading_base < 1:
        raise ValueError("heading base must be positive")
    return nh3.clean(
        _renderer(heading_base).render(source),
        tags=TAGS,
        attributes=ATTRIBUTES,
        link_rel="ugc nofollow noopener",
        url_schemes={"http", "https"},
    )


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {
            "p",
            "br",
            "hr",
            "pre",
            "blockquote",
            "li",
            "div",
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
        }:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in {
            "p",
            "pre",
            "blockquote",
            "li",
            "div",
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
        }:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def rendered_text(source: str) -> str:
    """Extract searchable text from the same sanitized rendering readers see.

    Link destinations and Markdown delimiters are not reader-visible words.
    This is derived data, not a separately authored or published summary.
    """
    parser = _TextExtractor()
    parser.feed(render_markdown(source))
    parser.close()
    return " ".join("".join(parser.parts).split())
