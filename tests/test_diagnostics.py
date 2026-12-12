import unittest
from unittest.mock import patch
from safe_update.cli import kernel_status, lock_names, main
from safe_update.backends import zypper

class DiagnosticsTests(unittest.TestCase):
    @patch('safe_update.backends.zypper.shutil.which', return_value='/usr/sbin/modinfo')
    def test_fixed_path(self, which):
        with patch.dict('os.environ', {'PATH':'/tmp'}):
            self.assertEqual(zypper.executable('modinfo'), '/usr/sbin/modinfo')
        which.assert_called_once_with('modinfo', path=zypper.SYSTEM_PATH)

    @patch('safe_update.cli.Path.read_text', return_value='620.70.06\n')
    @patch('safe_update.cli.zypper.run', return_value='620.70.06\n')
    def test_match(self, run, read):
        self.assertEqual(kernel_status()['status'], 'MATCH')
        run.return_value = '620.85.02'
        self.assertEqual(kernel_status()['status'], 'MISMATCH')
        run.side_effect = FileNotFoundError('modinfo')
        result = kernel_status()
        self.assertEqual(result['status'], 'UNKNOWN')
        self.assertIsNone(result['match'])
        self.assertTrue(result['errors'])

    def test_locks(self):
        self.assertEqual(lock_names('<stream><lock-list><lock name="a"/></lock-list></stream>'), ['a'])
        self.assertIsNone(lock_names('<stream/>'))
        self.assertIsNone(lock_names('<stream><lock-list><unexpected/></lock-list></stream>'))

    @patch('argparse.ArgumentParser.print_help')
    def test_no_args(self, help):
        self.assertEqual(main([]), 0)
        help.assert_called_once()
