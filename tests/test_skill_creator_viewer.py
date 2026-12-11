"""Check how the skill creator embeds evaluation output in the review page."""

from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest


VIEWER = Path(__file__).resolve().parents[1] / "skills/skill-creator/eval-viewer"


class ScriptCounter(HTMLParser):
    def __init__(self):
        super().__init__()
        self.count = 0

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self.count += 1


def count_scripts(html):
    parser = ScriptCounter()
    parser.feed(html)
    parser.close()
    return parser.count


class ReviewViewerTests(unittest.TestCase):
    @unittest.skipIf(sys.version_info < (3, 10),
                     "Bundled viewer annotations require Python 3.10 or newer")
    def test_embedded_output_preserves_the_script_element_and_data(self):
        spec = importlib.util.spec_from_file_location(
            "generate_review", VIEWER / "generate_review.py")
        review = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(review)

        output = (
            "Café\n</script>\n<script type=application/json>{}</script>\n"
            "<!-- sample comment -->\nFragment: <script"
        )
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            outputs = workspace / "run" / "outputs"
            outputs.mkdir(parents=True)
            (outputs / "report.txt").write_text(output, encoding="utf-8")
            runs = review.find_runs(workspace)
            html = review.generate_html(runs, "example")

        template = (VIEWER / "viewer.html").read_text(encoding="utf-8")
        self.assertEqual(count_scripts(html), count_scripts(template))
        declaration = "const EMBEDDED_DATA = "
        literal = html.partition(declaration)[2].splitlines()[0].removesuffix(";")
        self.assertNotIn("<", literal, "the embedded JSON contains raw HTML delimiters")
        embedded = json.loads(literal)
        self.assertEqual(embedded, {
            "skill_name": "example",
            "runs": runs,
            "previous_feedback": {},
            "previous_outputs": {},
        })
        self.assertEqual(embedded["runs"][0]["outputs"][0]["content"], output)
