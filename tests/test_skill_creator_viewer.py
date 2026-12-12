"""Check how the skill creator serves evaluation output and saves feedback."""

from functools import partial
from html.parser import HTMLParser
from http.client import HTTPConnection
from http.server import HTTPServer
import importlib.util
import json
from pathlib import Path
import re
import socket
import sys
import tempfile
from threading import Thread
import unittest


VIEWER = Path(__file__).resolve().parents[1] / "skills/skill-creator/eval-viewer"


def load_review():
    spec = importlib.util.spec_from_file_location(
        "generate_review", VIEWER / "generate_review.py")
    review = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(review)
    return review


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


@unittest.skipIf(sys.version_info < (3, 10),
                 "Bundled viewer annotations require Python 3.10 or newer")
class ReviewViewerTests(unittest.TestCase):
    def test_embedded_output_preserves_the_script_element_and_data(self):
        review = load_review()

        output = (
            "Cafe\n</script>\n<script type=application/json>{}</script>\n"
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

    def test_feedback_posts_declare_json(self):
        template = (VIEWER / "viewer.html").read_text(encoding="utf-8")
        feedback_fetch = r'fetch\(\s*"/api/feedback"'
        calls = re.findall(feedback_fetch + r'\s*(?:\)|,\s*\{(.*?)^\s*\}\))',
                           template, re.DOTALL | re.MULTILINE)
        self.assertEqual(len(calls), len(re.findall(feedback_fetch, template)))
        posts = [call for call in calls if re.search(r'\bmethod:\s*"POST"', call)]
        self.assertEqual(len(posts), 2)
        for post in posts:
            self.assertRegex(
                post, r'(?m)^\s*headers:\s*\{[^}]*"Content-Type":\s*"application/json"')


@unittest.skipIf(sys.version_info < (3, 10),
                 "Bundled viewer annotations require Python 3.10 or newer")
class ReviewServerTests(unittest.TestCase):
    def setUp(self):
        review = load_review()
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        workspace = Path(directory.name)
        outputs = workspace / "run" / "outputs"
        outputs.mkdir(parents=True)
        (outputs / "report.txt").write_text("An output\n", encoding="utf-8")
        self.feedback_path = workspace / "feedback.json"

        handler = partial(review.ReviewHandler, workspace, "example", self.feedback_path, {}, None)
        server = HTTPServer(("127.0.0.1", 0), handler)
        self.addCleanup(server.server_close)
        self.port = server.server_port
        self.host = f"localhost:{self.port}"
        self.forwarded_host = "localhost:8080" if self.port != 8080 else "localhost:8081"
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)

    def request(self, method, path, headers, body=None):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            connection.putrequest(method, path, skip_host=True)
            for name, value in headers:
                connection.putheader(name, value)
            if body is not None:
                connection.putheader("Content-Length", str(len(body)))
            connection.endheaders(body)
            with connection.getresponse() as response:
                response.read()
                return response.status
        finally:
            connection.close()

    def assert_feedback_refused(self, headers):
        body = b'{"reviews":[{"run_id":"run","feedback":"New review"}]}'
        for previous in (None, b'{ "reviews": [] }\n'):
            with self.subTest(existing_feedback=previous is not None):
                self.feedback_path.unlink(missing_ok=True)
                if previous is not None:
                    self.feedback_path.write_bytes(previous)
                status = self.request("POST", "/api/feedback", headers, body)
                saved = self.feedback_path.read_bytes() if self.feedback_path.exists() else None
                self.assertEqual((status, saved), (403, previous))

    def test_accepts_local_feedback(self):
        cases = (
            ("localhost", self.host, f"http://{self.host}", "application/json"),
            ("IPv4", f"127.0.0.1:{self.port}", f"http://127.0.0.1:{self.port}", "application/json"),
            ("IPv6", f"[::1]:{self.port}", f"http://[::1]:{self.port}", "application/json"),
            ("no port", "[::1]", "http://[::1]", "application/json"),
            ("forwarded port", self.forwarded_host, f"http://{self.forwarded_host}", "application/json"),
            ("host case", self.host.upper(), f"http://{self.host}", "application/json"),
            ("no origin", self.host, None, "application/json"),
            ("media parameters", self.host, f"http://{self.host}", "application/json; charset=utf-8"),
            ("media type case", self.host, f"http://{self.host}", "Application/JSON"),
        )
        for name, host, origin, content_type in cases:
            with self.subTest(name=name):
                headers = [("Host", host), ("Content-Type", content_type)]
                if origin is not None:
                    headers.append(("Origin", origin))
                data = {"reviews": [{"run_id": "run", "feedback": name}], "status": "complete"}
                status = self.request("POST", "/api/feedback", headers, json.dumps(data).encode())
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(self.feedback_path.read_bytes()), data)

    def test_refuses_wrong_origin(self):
        for origins in (
            ("https://example.com",),
            (f"http://{self.forwarded_host}",),
            (f"https://{self.host}",),
            ("null",),
            ("",),
            (f"http://{self.host}", "https://example.com"),
        ):
            with self.subTest(origins=origins):
                headers = [("Host", self.host), ("Content-Type", "application/json")]
                headers.extend(("Origin", origin) for origin in origins)
                self.assert_feedback_refused(headers)

    def test_refuses_wrong_content_type(self):
        for content_types in (
            ("text/plain",),
            ("application/x-www-form-urlencoded",),
            ("application/jsonp",),
            (),
            ("application/json", "text/plain"),
        ):
            with self.subTest(content_types=content_types):
                headers = [("Host", self.host), ("Origin", f"http://{self.host}")]
                headers.extend(("Content-Type", content_type) for content_type in content_types)
                self.assert_feedback_refused(headers)

    def test_refuses_feedback_with_invalid_host(self):
        for hosts in (
            (f"attacker.example:{self.port}",),
            (f"evil.localhost:{self.port}",),
            (),
            ("",),
            ("localhost:",),
            ("localhost:invalid",),
            ("localhost:80:81",),
            ("::1",),
            (self.host, "127.0.0.1"),
        ):
            with self.subTest(hosts=hosts):
                headers = [("Host", host) for host in hosts]
                headers.append(("Content-Type", "application/json"))
                if hosts:
                    headers.append(("Origin", f"http://{hosts[0]}"))
                self.assert_feedback_refused(headers)

    def test_checks_host_before_dispatch(self):
        cases = (
            ("GET", "/", 200),
            ("GET", "/index.html", 200),
            ("GET", "/api/feedback", 200),
            ("GET", "/missing", 404),
            ("POST", "/missing", 404),
            ("OPTIONS", "/api/feedback", 501),
        )
        for method, path, local_status in cases:
            for host, expected in (
                (self.host, local_status),
                (self.forwarded_host, local_status),
                (f"attacker.example:{self.port}", 403),
            ):
                with self.subTest(method=method, path=path, host=host):
                    self.assertEqual(self.request(method, path, [("Host", host)]), expected)

    def test_refuses_http_0_9(self):
        refusal = (
            b"The review server only answers requests addressed to localhost, 127.0.0.1 or [::1].\n"
        )
        for path in ("/", "/api/feedback"):
            with self.subTest(path=path):
                with socket.create_connection(("127.0.0.1", self.port), timeout=5) as connection:
                    connection.sendall(f"GET {path}\r\n".encode("ascii"))
                    connection.shutdown(socket.SHUT_WR)
                    with connection.makefile("rb") as response:
                        self.assertEqual(response.read(), refusal)

    def test_local_invalid_feedback_still_returns_500(self):
        headers = [
            ("Host", self.host), ("Origin", f"http://{self.host}"),
            ("Content-Type", "application/json"),
        ]
        for body in (b"[]", b"{}", b"{"):
            with self.subTest(body=body):
                self.assertEqual(self.request("POST", "/api/feedback", headers, body), 500)
                self.assertFalse(self.feedback_path.exists())
