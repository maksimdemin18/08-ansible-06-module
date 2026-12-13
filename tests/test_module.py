"""Run the actual module with JSON input; no Ansible mocks are used."""

import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest


MODULE = Path(__file__).resolve().parents[1] / 'plugins/modules/my_own_module.py'


class FileModuleTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.directory = Path(self.temporary_directory.name)
        self.path = self.directory / 'example.txt'

    def run_module(self, path, content, check=False, success=True):
        parameters = {'path': str(path), 'content': content}
        if check:
            parameters['_ansible_check_mode'] = True
        process = subprocess.run(
            [sys.executable, str(MODULE)],
            input=json.dumps({'ANSIBLE_MODULE_ARGS': parameters}),
            text=True,
            encoding='utf-8',
            capture_output=True,
            cwd=self.directory,
            timeout=30,
        )
        try:
            result = json.loads(process.stdout)
        except ValueError:
            self.fail('Invalid JSON: {0}\nstderr: {1}'.format(process.stdout, process.stderr))
        if success:
            self.assertEqual(process.returncode, 0, result)
            self.assertFalse(result.get('failed', False), result)
        else:
            self.assertNotEqual(process.returncode, 0, result)
            self.assertTrue(result.get('failed'), result)
            self.assertTrue(result.get('msg'), result)
        return result

    def test_create_repeat_and_update(self):
        self.assertTrue(self.run_module(self.path, 'first')['changed'])
        self.assertEqual(self.path.read_bytes(), b'first')
        os.utime(self.path, ns=(1_600_000_000_000_000_000, 1_600_000_000_000_000_000))
        before = self.path.stat().st_mtime_ns
        self.assertFalse(self.run_module(self.path, 'first')['changed'])
        self.assertEqual(self.path.stat().st_mtime_ns, before)
        self.assertTrue(self.run_module(self.path, 'second')['changed'])
        self.assertEqual(self.path.read_bytes(), b'second')
        self.assertFalse(self.run_module(self.path, 'second')['changed'])

    def test_empty_content(self):
        self.assertTrue(self.run_module(self.path, '')['changed'])
        self.assertEqual(self.path.read_bytes(), b'')
        self.assertFalse(self.run_module(self.path, '')['changed'])
        self.path.write_bytes(b'old content')
        self.assertTrue(self.run_module(self.path, '')['changed'])
        self.assertEqual(self.path.read_bytes(), b'')

    def test_utf8_and_line_endings_are_preserved(self):
        content = 'Первая строка\r\nВторая строка\nПоследняя строка'
        self.assertTrue(self.run_module(self.path, content)['changed'])
        self.assertEqual(self.path.read_bytes(), content.encode('utf-8'))
        self.assertFalse(self.run_module(self.path, content)['changed'])

    def test_check_mode_does_not_create_file(self):
        self.assertTrue(self.run_module(self.path, 'new', check=True)['changed'])
        self.assertFalse(self.path.exists())

    def test_check_mode_does_not_update_file(self):
        self.path.write_bytes(b'original')
        before = self.path.stat().st_mtime_ns
        self.assertTrue(self.run_module(self.path, 'new', check=True)['changed'])
        self.assertEqual(self.path.read_bytes(), b'original')
        self.assertEqual(self.path.stat().st_mtime_ns, before)

    def test_check_mode_reports_no_change_for_matching_content(self):
        self.path.write_bytes(b'same')
        before = self.path.stat().st_mtime_ns
        self.assertFalse(self.run_module(self.path, 'same', check=True)['changed'])
        self.assertEqual(self.path.read_bytes(), b'same')
        self.assertEqual(self.path.stat().st_mtime_ns, before)

    def test_invalid_destinations_fail_without_modification(self):
        self.path.write_bytes(b'original')
        symlink = self.directory / 'link.txt'
        symlink.symlink_to(self.path)
        missing_parent = self.directory / 'missing'
        for path in (missing_parent / 'file.txt', 'relative.txt', self.directory, symlink):
            with self.subTest(path=str(path)):
                self.run_module(path, 'new', success=False)
        self.assertEqual(self.path.read_bytes(), b'original')
        self.assertTrue(symlink.is_symlink())
        self.assertFalse(missing_parent.exists())
        self.assertFalse((self.directory / 'relative.txt').exists())

    def test_update_preserves_existing_file_permissions(self):
        self.path.write_bytes(b'original')
        self.path.chmod(0o640)
        self.assertTrue(self.run_module(self.path, 'updated')['changed'])
        self.assertEqual(self.path.read_bytes(), b'updated')
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o640)


if __name__ == '__main__':
    unittest.main()
