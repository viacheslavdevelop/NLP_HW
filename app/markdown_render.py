import nh3
from markdown_it import MarkdownIt

_parser = MarkdownIt("commonmark", {"html": True})

def render_markdown(source: str) -> str:
    return nh3.clean(
        _parser.render(source),
        tags={"a", "blockquote", "br", "code", "del", "em", "h1", "h2", "h3", "h4", "hr", "li", "ol", "p", "pre", "strong", "table", "tbody", "td", "th", "thead", "tr", "ul"},
        attributes={"a": {"href", "title"}},
        url_schemes={"http", "https", "mailto"},
    )