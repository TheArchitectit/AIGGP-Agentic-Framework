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

        reader = self.root.parent / 'reader'
        self.git('clone', '-q', '../remote.git', str(reader))
        archive = f'preserve/example/{self.tip}'
        self.assertEqual(self.git('-C', reader, 'rev-parse', 'origin/' + archive), self.tip)
        receipts = self.git('-C', reader, 'for-each-ref', '--format=%(refname:short)',
                            'refs/remotes/origin/retirement-review/' + self.tip).splitlines()
        self.assertEqual(len(receipts), 1)
        self.assertEqual(self.git('-C', reader, 'rev-parse', receipts[0] + '^'), self.tip)
        message = self.git('-C', reader, 'show', '-s', '--format=%B', receipts[0]).splitlines()
        for line in ('Source: refs/heads/work/example', 'Revision: ' + self.tip,
                     'Preservation ref: refs/heads/' + archive, 'Disposition: landed'):
            self.assertIn(line, message)

    def test_finish_preserves_dirty_main_in_another_worktree(self):
        sibling = self.root.parent / 'main checkout'
        self.git('worktree', 'add', '-q', str(sibling), 'main')
        pending = sibling / 'pending'
        pending.write_text('staged')
        self.git('-C', sibling, 'add', 'pending')
        pending.write_text('unstaged')
        result = self.finish()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git('-C', sibling, 'rev-parse', 'HEAD'), self.base)
        self.assertEqual(self.git('-C', sibling, 'show', ':pending'), 'staged')
        self.assertEqual(pending.read_text(), 'unstaged')
        self.assertEqual(self.git('rev-parse', 'origin/main'), self.tip)
        self.assertEqual(self.git('ls-remote', '--heads', 'origin', 'work/example'), '')
        self.assertTrue(self.git('ls-remote', 'origin', 'refs/heads/retirement-review/*'))

    def test_rejected_receipt_retains_work_for_retry(self):
        hook = self.root.parent / 'remote.git' / 'hooks' / 'update'
        hook.write_text('#!/bin/sh\ncase "$1" in refs/heads/retirement-review/*) exit 1;; esac\n')
        hook.chmod(0o755)
        failed = self.finish()
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn('atomic retirement refused', failed.stderr)
        self.assertEqual(self.git('ls-remote', 'origin', 'main').split()[0], self.tip)
        self.assertEqual(self.git('ls-remote', 'origin', 'refs/heads/work/example').split()[0],
                         self.tip)
        self.assertEqual(self.git('ls-remote', 'origin', 'refs/heads/preserve/*',
                                  'refs/heads/retirement-review/*'), '')
        hook.unlink()
        retried = self.finish()
        self.assertEqual(retried.returncode, 0, retried.stderr)
        self.assertEqual(self.git('ls-remote', 'origin', 'refs/heads/work/example'), '')

    def test_resume_with_only_landed_local_branch(self):
        self.git('push', 'origin', self.tip + ':refs/heads/main', ':refs/heads/work/example')
        resumed = self.finish()
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertEqual(self.git('branch', '--list', 'work/example'), '')
        self.assertEqual(self.git('ls-remote', 'origin', 'refs/heads/preserve/example/' +
                                  self.tip).split()[0], self.tip)
        self.assertTrue(self.git('ls-remote', 'origin', 'refs/heads/retirement-review/*'))

    def test_finish_preserves_git_valid_work_branch_names(self):
        branch = 'work/docs+review'
        self.git('branch', '-m', branch)
        self.git('push', '-q', 'origin', branch, ':refs/heads/work/example')
        result = self.finish(branch)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git('ls-remote', 'origin', 'refs/heads/' + branch), '')
        self.assertEqual(self.git('ls-remote', 'origin', 'refs/heads/preserve/docs+review/' +
                                  self.tip).split()[0], self.tip)

    def test_checkout_of_newer_main_preserves_running_helpers(self):
        scripts = self.root / 'scripts'
        scripts.mkdir()
        for name in ('finish-work.sh', 'retire-work.sh'):
            (scripts / name).write_bytes((SCRIPT.parent / name).read_bytes())
        self.git('add', 'scripts')
        self.git('commit', '-qm', 'reviewed landing tools')
        tip = self.git('rev-parse', 'HEAD')
        self.git('push', '-q', 'origin', 'work/example', 'HEAD:refs/heads/main')
        self.git('switch', 'main')
        self.git('merge', '--ff-only', tip)
        (scripts / 'retire-work.sh').write_text('#!/bin/sh\nexit 97\n')
        self.git('commit', '-qam', 'different later retirement helper')
        self.git('push', '-q', 'origin', 'main')
        self.git('switch', 'work/example')
        result = subprocess.run(['bash', 'scripts/finish-work.sh', 'work/example', tip],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git('ls-remote', 'origin', 'refs/heads/preserve/example/' +
                                  tip).split()[0], tip)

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
