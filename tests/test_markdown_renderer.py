import unittest

from core.markdown_renderer import markdown_html


class MarkdownRendererTests(unittest.TestCase):
    def test_renders_markdown_structures_code_and_math(self):
        rendered = markdown_html(
            "# Answer\n\n| A | B |\n| --- | --- |\n| 1 | 2 |\n\n"
            "```python\nprint('ok')\n```\n\nInline $x^2$ and display $$\\frac{1}{2}$$."
        )
        self.assertIn("<h1>Answer</h1>", rendered)
        self.assertIn("<table>", rendered)
        self.assertIn('class="codehilite"', rendered)
        self.assertIn('class="math-inline"', rendered)
        self.assertIn("<sup>2</sup>", rendered)
        self.assertIn('class="math-display"', rendered)
        self.assertIn("(1)/(2)", rendered)

    def test_escapes_untrusted_html_and_unsafe_links(self):
        rendered = markdown_html(
            '<script>alert("x")</script>\n\n'
            '[unsafe](javascript:alert(1))\n\n'
            '<img src="x" onerror="alert(1)">'
        )
        self.assertNotIn("<script", rendered)
        self.assertNotIn("<img", rendered)
        self.assertNotIn("href=", rendered)


if __name__ == "__main__":
    unittest.main()
