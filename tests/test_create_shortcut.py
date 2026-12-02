import os
import tempfile
import unittest
from unittest import mock

from pingwizard import create_shortcut


class ShortcutTest(unittest.TestCase):
    def test_shortcut_targets_active_wizard_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'PINGWizard.bat')
            with mock.patch.dict(os.environ, {'CONDA_PREFIX': r'Z:\conda\envs\pingwizard',
                                             'CONDA_EXE': 'conda'}), \
                    mock.patch.object(create_shortcut.subprocess, 'run') as run, \
                    mock.patch.object(create_shortcut, 'get_shortcut_location', return_value=directory), \
                    mock.patch.object(create_shortcut.platform, 'system', return_value='Windows'):
                run.return_value.stdout = 'Z:\\conda\n'
                create_shortcut.create_shortcut()
            with open(path, encoding='utf-8') as file:
                content = file.read()
            self.assertIn('set "conda_env=Z:\\conda\\envs\\pingwizard"', content)
            self.assertIn('call "%conda_base%\\Scripts\\activate" "%conda_env%"', content)
            self.assertIn('if errorlevel 1', content)

    def test_existing_shortcut_is_not_overwritten_without_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'PINGWizard.bat')
            with open(path, 'w', encoding='utf-8') as file:
                file.write('keep this')
            with mock.patch.dict(os.environ, {'CONDA_PREFIX': r'Z:\conda\envs\pingwizard',
                                             'CONDA_EXE': 'conda'}), \
                    mock.patch.object(create_shortcut.subprocess, 'run') as run, \
                    mock.patch.object(create_shortcut, 'get_shortcut_location', return_value=directory), \
                    mock.patch.object(create_shortcut.platform, 'system', return_value='Windows'), \
                    mock.patch.object(create_shortcut.sg, 'popup_yes_no', return_value='No'):
                run.return_value.stdout = 'Z:\\conda\n'
                create_shortcut.create_shortcut()
            with open(path, encoding='utf-8') as file:
                self.assertEqual(file.read(), 'keep this')


if __name__ == '__main__':
    unittest.main()
