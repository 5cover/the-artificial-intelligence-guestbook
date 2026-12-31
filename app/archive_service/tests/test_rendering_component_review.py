"""Independent rendering contract probes for invariant I19."""

from html.parser import HTMLParser

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from archive_service.rendering import render_markdown, rendered_text


class OutputParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag, dict(attrs)))


@pytest.mark.parametrize(
    "source",
    [
        '<script>alert(1)</script><img src="https://example.test/x">',
        "[click](javascript:alert%281%29)",
        "[click](data:text/html,test)",
        "[click](vbscript:msgbox%281%29)",
        "[click](mailto:user@example.test)",
        "[click](//example.test/x)",
        "[click](/relative)",
        "[click](java&#x73;cript:alert%281%29)",
        "![alt](https://example.test/image)",
        '<svg onload="alert(1)"><foreignObject>x</foreignObject></svg>',
    ],
)
def test_invariant_i19_hostile_corpus(source: str) -> None:
    parser = OutputParser()
    parser.feed(render_markdown(source))
    assert all(tag not in {"script", "img", "svg", "iframe"} for tag, _ in parser.tags)
    assert all(tag != "a" for tag, _ in parser.tags)


@given(st.text(max_size=300))
@settings(max_examples=150, deadline=None)
def test_invariant_i19_generated_output(source: str) -> None:
    parser = OutputParser()
    parser.feed(render_markdown(source))
    for tag, attrs in parser.tags:
        assert tag not in {"img", "script", "iframe", "svg", "style"}
        assert not any(name.startswith("on") for name in attrs)
        if tag == "a":
            assert attrs["href"] is not None
            assert attrs["href"].lower().startswith(("https://", "http://"))
            assert attrs["rel"] is not None
            assert set(attrs["rel"].split()) == {"ugc", "nofollow", "noopener"}


@pytest.mark.parametrize("base", [1, 2, 5, 6, 12])
@pytest.mark.parametrize("level", range(1, 7))
def test_invariant_i19_heading_rebase(base: int, level: int) -> None:
    output = render_markdown("#" * level + " title", base)
    computed = level + base
    expected = (
        f"<h{computed}>title</h{computed}>"
        if computed <= 6
        else f'<div role="heading" aria-level="{computed}">title</div>'
    )
    assert output == expected


@pytest.mark.parametrize("base", [0, -1])
def test_invariant_i19_heading_base_rejects_nonpositive_values(base: int) -> None:
    with pytest.raises(ValueError, match="heading base must be positive"):
        render_markdown("# title", base)


def test_visible_text_and_plain_commonmark() -> None:
    source = (
        "# Heading\n\n**bold** [label](https://example.test/path)\n\n- first\n- second"
    )
    assert rendered_text(source) == "Heading bold label first second"
    assert render_markdown("<b>literal</b>") == "<p>&lt;b&gt;literal&lt;/b&gt;</p>\n"
    assert "<table" not in render_markdown("a | b\n--- | ---\nx | y")
    assert (
        render_markdown("![plain alt](https://example.test/a)") == "<p>plain alt</p>\n"
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("![a &lt;b&gt;bold&lt;/b&gt;](https://example.test/a)", "a <b>bold</b>"),
        (
            "![a <script>alert(1)</script> z](https://example.test/a)",
            "a <script>alert(1)</script> z",
        ),
    ],
)
def test_image_alternative_text_is_preserved(source: str, expected: str) -> None:
    assert rendered_text(source) == expected
