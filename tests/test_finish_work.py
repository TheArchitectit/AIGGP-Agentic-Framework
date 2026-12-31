"""Exercise landing and cleanup against a disposable bare origin."""
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/finish-work.sh'


class FinishWork(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, text=True).strip()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git('init', '-q', '--bare', '-b', 'main', 'remote.git')
        self.git('clone', '-q', 'remote.git', 'client')
        self.root /= 'client'
        self.git('config', 'user.email', 'writer@example.invalid')
        self.git('config', 'user.name', 'Fixture')
        self.git('commit', '-qm', 'base', '--allow-empty')
        self.git('push', '-q', 'origin', 'main', 'main:refs/claims/ledger')
        self.base = self.git('rev-parse', 'HEAD')
        self.git('switch', '-qc', 'work/example')
        self.git('commit', '-qm', 'work', '--allow-empty')
        self.tip = self.git('rev-parse', 'HEAD')
        self.git('push', '-q', 'origin', 'work/example')

    def finish(self, branch='work/example'):
        return subprocess.run(['bash', SCRIPT, branch, self.tip], cwd=self.root,
                              text=True, capture_output=True)

    def test_land_then_clean_and_retry(self):
        for _ in range(2):
            result = self.finish()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(self.git('branch', '--show-current'), 'main')
            self.assertEqual(self.git('rev-parse', 'main'), self.tip)
            self.assertEqual(self.git('branch', '--list', 'work/example'), '')
            self.assertEqual(self.git('ls-remote', '--heads', 'origin', 'work/example'), '')
            self.assertEqual(self.git('ls-remote', 'origin', 'main').split()[0], self.tip)
            self.assertEqual(self.git('ls-remote', 'origin', 'refs/claims/ledger').split()[0], self.base)

    def test_new_remote_tip_survives(self):
        """collab-branch-01 keeps another writer's new revision after review."""
        other = self.git('commit-tree', 'HEAD^{tree}', '-p', self.tip, '-m', 'new work')
        self.git('push', '-q', 'origin', other + ':refs/heads/work/example')
        self.assertNotEqual(self.finish().returncode, 0)
        self.assertEqual(self.git('ls-remote', 'origin', 'work/example').split()[0], other)
        self.assertEqual(self.git('ls-remote', 'origin', 'main').split()[0], self.base)

    def test_divergence_dirty_tree_and_reserved_refs(self):
        for name in ['main', 'refs/claims/ledger', 'backup/pre-alpha']:
            self.assertNotEqual(self.finish(name).returncode, 0)
        note = self.root / 'uncommitted'
        note.write_text('unfinished')
        self.assertNotEqual(self.finish().returncode, 0)
        self.git('add', 'uncommitted')
        self.assertNotEqual(self.finish().returncode, 0)
        self.git('stash', 'push', '-q')
        other = self.git('commit-tree', 'HEAD^{tree}', '-p', self.base, '-m', 'new main')
        self.git('push', '-q', 'origin', other + ':refs/heads/main')
        self.assertNotEqual(self.finish().returncode, 0)
        self.assertEqual(self.git('ls-remote', 'origin', 'main').split()[0], other)
        self.assertEqual(self.git('ls-remote', 'origin', 'work/example').split()[0], self.tip)

if __name__ == "__main__":
    unittest.main()
