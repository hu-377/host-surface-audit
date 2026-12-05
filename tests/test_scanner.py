import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hostaudit.scanner import collect, sha, TARGETS  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, rel, content="x", mode=None):
        p = os.path.join(self.home, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(content)
        if mode is not None:
            os.chmod(p, mode)
        return p


class TestEmpty(Base):
    def test_empty_home_all_categories_present(self):
        r = collect(self.home)
        self.assertEqual(set(r), set(TARGETS))

    def test_empty_home_all_lists_empty(self):
        r = collect(self.home)
        self.assertTrue(all(v == [] for v in r.values()))

    def test_git_subdir_alone_not_enough(self):
        os.makedirs(os.path.join(self.home, ".config/git"), exist_ok=True)
        self.assertEqual(collect(self.home)["global-git-ignore"], [])


class TestGitIgnore(Base):
    def test_detect_global_ignore(self):
        self.make(".config/git/ignore", "**/.claude/settings.local.json\n")
        self.assertEqual(len(collect(self.home)["global-git-ignore"]), 1)

    def test_detect_gitignore_global(self):
        self.make(".gitignore_global", "*.log\n")
        self.assertEqual(len(collect(self.home)["global-git-ignore"]), 1)

    def test_both_ignore_files(self):
        self.make(".config/git/ignore")
        self.make(".gitignore_global")
        self.assertEqual(len(collect(self.home)["global-git-ignore"]), 2)


class TestDesktop(Base):
    def test_detect_handler(self):
        self.make(".local/share/applications/claude-code-url-handler.desktop",
                  "[Desktop Entry]\nMimeType=x-scheme-handler/claude-cli;\n")
        self.assertEqual(len(collect(self.home)["desktop-handler"]), 1)

    def test_unrelated_desktop_ignored(self):
        self.make(".local/share/applications/other.desktop")
        self.assertEqual(collect(self.home)["desktop-handler"], [])


class TestIdentity(Base):
    def test_detect_claude_json(self):
        self.make(".claude.json", '{"machineID":"abc"}\n')
        self.assertEqual(len(collect(self.home)["identity"]), 1)

    def test_detect_both_identity_files(self):
        self.make(".claude.json")
        self.make(".claude/settings.json")
        self.assertEqual(len(collect(self.home)["identity"]), 2)


class TestSession(Base):
    def test_detect_history(self):
        self.make(".claude/history.jsonl", "{}\n")
        self.assertEqual(len(collect(self.home)["session"]), 1)

    def test_detect_project_jsonl(self):
        self.make(".claude/projects/-tmp-demo/abc.jsonl", "{}\n")
        self.assertEqual(len(collect(self.home)["session"]), 1)


class TestNpm(Base):
    def test_detect_npm_log(self):
        self.make(".npm/_logs/2026-01-01T00_00_00_000Z-debug-0.log")
        self.assertEqual(len(collect(self.home)["npm"]), 1)

    def test_npm_content_not_mistaken_for_ignore(self):
        self.make(".npm/_cacache/tmp/abc")
        self.assertEqual(collect(self.home)["global-git-ignore"], [])


class TestSha(unittest.TestCase):
    def test_sha_is_16_hex(self):
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"hello")
            p = f.name
        try:
            v = sha(p)
            self.assertEqual(len(v), 16)
            self.assertTrue(all(c in "0123456789abcdef" for c in v))
        finally:
            os.unlink(p)


if __name__ == "__main__":
    unittest.main(verbosity=2)
