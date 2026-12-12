"""Offline end-to-end checks with fictitious future RPM and solver data."""
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from safe_update.cli import main, lock_names
from safe_update.preflight import conflicts, lock_hits
from safe_update.models import Package


class Future(unittest.TestCase):
    def run_case(self, missing='', locks='<locks><lock name="nvidia-*"/></locks>',
                 duplicate=False, refuse=False):
        names = ['nvidia-gl-G07', 'cuda-drivers']
        rpm = ''.join(f'{n}\t620.70.06-1\tx86_64\n' for n in names)
        rpm += 'cuda-toolkit\t13.1-1\tx86_64\n'
        rows = ''.join(f'<solvable kind="package" name="{n}" arch="x86_64" '
                       f'edition="620.99.01-1" repository="NVIDIA"/>'
                       for n in names if n != missing)
        if duplicate:
            rows += rows.replace('NVIDIA', 'CUDA')
        search = f'<stream><solvable-list>{rows}</solvable-list></stream>'
        summary = '' if refuse else rows
        solver = f'<stream><install-summary><to-upgrade>{summary}</to-upgrade></install-summary></stream>'
        cfg = dict(name='test', packages=names[:1], architecture='x86_64')
        with patch('safe_update.cli.load', return_value=cfg), \
             patch('safe_update.cli.kernel_status', return_value={}), \
             patch('safe_update.cli.zypper.run', side_effect=[rpm,search,locks]), \
             patch('safe_update.transaction.run', return_value=solver) as run, \
             redirect_stdout(io.StringIO()) as out:
            code = main(['--dry-run','--json'])
        data = json.loads(out.getvalue())
        self.assertFalse(data['installation_approved'])
        self.assertEqual(data['cuda_driver_packages'], ['cuda-drivers'])
        return code, data, run

    def test_complete(self):
        code, data, run = self.run_case()
        self.assertEqual(code, 0)
        self.assertEqual(data['lock_matches'], {'nvidia-gl-G07':['nvidia-*']})
        run.assert_called_once_with(['zypper','--non-interactive','--no-refresh',
            '--xmlout','install','--dry-run','--no-recommends',
            'nvidia-gl-G07.x86_64=620.99.01-1','cuda-drivers.x86_64=620.99.01-1'])

    def test_incomplete(self):
        code, data, run = self.run_case(missing='cuda-drivers')
        self.assertEqual(data['missing_by_version']['620.99.01'], ['cuda-drivers'])
        run.assert_not_called()

    def test_ambiguous(self):
        code, data, run = self.run_case(duplicate=True)
        self.assertEqual(code, 4)
        self.assertIn('CUDA', data['blockers'][0])
        run.assert_not_called()

    def test_refusal(self):
        code, data, run = self.run_case(refuse=True)
        self.assertEqual(code, 4)
        self.assertIn('cuda-drivers', str(data['simulation']['reasons']))

    def test_unknown_locks(self):
        code, data, run = self.run_case(locks='<locks><lock name="a"/><other/></locks>')
        self.assertEqual(code, 4)
        run.assert_not_called()

    def test_branch(self):
        p = Package('cuda-drivers-620','630.10.01-1')
        self.assertIn('branch 620', conflicts([p.name],[p],p.version)[0])

    def test_patterns(self):
        self.assertEqual(lock_hits(['a','b'],['b','c*']), {'b':['b']})
        self.assertIsNone(lock_names('<stream/>'))

    def test_multiple_names_per_lock(self):
        xml = '<stream><locks><lock number="1"><name>nvidia-*</name><name>cuda-*</name><type>package</type></lock></locks></stream>'
        self.assertEqual(lock_names(xml), ['cuda-*', 'nvidia-*'])
