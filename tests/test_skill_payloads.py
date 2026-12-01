from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class SkillPayloadTests(unittest.TestCase):
    def test_body_budget(self):
        for name in ("diagram-design", "skill-creator"):
            with self.subTest(name=name):
                data = (ROOT / "skills" / name / "SKILL.md").read_bytes()
                front, separator, body = data.partition(b"\n---\n")
                self.assertTrue(front.startswith(b"---\n") and separator)
                self.assertLessEqual(len(body), 24000)


if __name__ == "__main__":
    unittest.main()
