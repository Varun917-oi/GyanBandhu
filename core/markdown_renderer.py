"""Safe Markdown-to-HTML rendering for assistant responses."""
from html import escape
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit

import markdown


_ALLOWED_TAGS = {
    "a", "blockquote", "br", "code", "div", "em", "h1", "h2", "h3", "h4",
    "hr", "li", "ol", "p", "pre", "span", "strong", "sub", "sup", "table",
    "tbody", "td", "th", "thead", "tr", "ul",
}
_VOID_TAGS = {"br", "hr"}
_CLASS_PATTERN = re.compile(r"^[a-zA-Z0-9 _-]{1,160}$")
_DISPLAY_MATH = re.compile(r"\$\$(.+?)\$\$|\\\[(.+?)\\\]", re.DOTALL)
_INLINE_MATH = re.compile(r"\\\((.+?)\\\)|(?<!\\)(?<!\$)\$(?!\$)(.+?)(?<!\\)\$(?!\$)", re.DOTALL)
_GREEK = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε",
    "theta": "θ", "lambda": "λ", "mu": "μ", "pi": "π", "rho": "ρ",
    "sigma": "σ", "phi": "φ", "omega": "ω", "Delta": "Δ", "Sigma": "Σ",
    "Omega": "Ω",
}


def _format_math(source: str) -> str:
    source = source.strip().replace(r"\left", "").replace(r"\right", "")
    fraction = re.compile(r"\\(?:d?frac)\{([^{}]+)\}\{([^{}]+)\}")
    for _ in range(12):
        source, count = fraction.subn(r"(\1)/(\2)", source)
        if not count:
            break
    source = re.sub(r"\\sqrt\{([^{}]+)\}", r"√(\1)", source)
    source = re.sub(r"\\text\{([^{}]+)\}", r"\1", source)
    source = re.sub(r"\\([A-Za-z]+)", lambda match: _GREEK.get(match.group(1), {
        "times": "×", "cdot": "·", "le": "≤", "leq": "≤", "ge": "≥",
        "geq": "≥", "neq": "≠", "approx": "≈", "infty": "∞",
    }.get(match.group(1), match.group(1))), source)
    source = source.replace("{", "").replace("}", "")
    source = escape(source)
    source = re.sub(r"\^\(([^()]*)\)|\^\{([^{}]+)\}|\^([A-Za-z0-9+-])",
                    lambda match: "<sup>" + escape(next(group for group in match.groups() if group is not None)) + "</sup>", source)
    source = re.sub(r"_(?:\{([^{}]+)\}|([A-Za-z0-9+-]))",
                    lambda match: "<sub>" + escape(next(group for group in match.groups() if group is not None)) + "</sub>", source)
    return source


def _replace_math(text: str) -> str:
    def convert(segment: str) -> str:
        placeholders = []

        def protect(match, display):
            expression = next(group for group in match.groups() if group is not None)
            placeholders.append(
                f'<span class="{"math-display" if display else "math-inline"}">{_format_math(expression)}</span>'
            )
            return f"GBMATHPLACEHOLDER{len(placeholders) - 1}TOKEN"

        segment = _DISPLAY_MATH.sub(lambda match: protect(match, True), segment)
        segment = _INLINE_MATH.sub(lambda match: protect(match, False), segment)
        for index, markup in enumerate(placeholders):
            segment = segment.replace(f"GBMATHPLACEHOLDER{index}TOKEN", markup)
        return segment

    parts = re.split(r"(```[\s\S]*?```|`[^`\n]*`)", text)
    return "".join(part if part.startswith("`") else convert(part) for part in parts)


class _HtmlSanitizer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.open_tags = []

    def handle_starttag(self, tag, attrs):
        if tag not in _ALLOWED_TAGS:
            return
        safe_attrs = []
        for name, value in attrs:
            if value is None:
                continue
            if name == "class" and _CLASS_PATTERN.fullmatch(value):
                safe_attrs.append(f'class="{escape(value, quote=True)}"')
            elif tag == "a" and name == "href":
                try:
                    scheme = urlsplit(value).scheme.casefold()
                except ValueError:
                    continue
                if scheme in ("http", "https", "mailto"):
                    safe_attrs.append(f'href="{escape(value, quote=True)}"')
        attr_text = (" " + " ".join(safe_attrs)) if safe_attrs else ""
        self.parts.append(f"<{tag}{attr_text}>")
        if tag not in _VOID_TAGS:
            self.open_tags.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in _VOID_TAGS and self.open_tags and self.open_tags[-1] == tag:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag not in self.open_tags:
            return
        while self.open_tags:
            current = self.open_tags.pop()
            self.parts.append(f"</{current}>")
            if current == tag:
                break

    def handle_data(self, data):
        self.parts.append(escape(data))

    def finish(self):
        while self.open_tags:
            self.parts.append(f"</{self.open_tags.pop()}>")
        return "".join(self.parts)


def markdown_html(text: str) -> str:
    rendered = markdown.markdown(
        _replace_math(text),
        extensions=("fenced_code", "tables", "sane_lists", "codehilite"),
        extension_configs={"codehilite": {"guess_lang": False}},
        output_format="html5",
    )
    sanitizer = _HtmlSanitizer()
    sanitizer.feed(rendered)
    sanitizer.close()
    return sanitizer.finish()


def markdown_stylesheet() -> str:
    from pygments.formatters import HtmlFormatter

    return (
        "body { color: #e4f2fa; font-family: 'Segoe UI'; }"
        "p { margin: 0.35em 0; }"
        "h1, h2, h3, h4 { color: #8deafa; margin: 0.7em 0 0.3em; }"
        "blockquote { border-left: 3px solid #39d7f1; margin-left: 0.3em; padding-left: 0.8em; color: #aabccc; }"
        "table { border-collapse: collapse; } th, td { border: 1px solid #365066; padding: 4px 8px; }"
        "pre { white-space: pre-wrap; }"
        ".math-inline { font-family: 'Cambria Math', serif; font-size: 1.05em; }"
        ".math-display { display: block; text-align: center; padding: 0.4em; font-family: 'Cambria Math', serif; font-size: 1.15em; }"
        + HtmlFormatter(style="monokai").get_style_defs(".codehilite")
    )
