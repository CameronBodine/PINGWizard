import json
import unittest
from unittest import mock

from pingwizard import environments, gui_wizard


class EnvironmentTest(unittest.TestCase):
    def test_discovers_installed_utilities_independently(self):
        info = {'root_prefix': r'Z:\conda', 'envs': [
            r'Z:\conda\envs\ping', r'Z:\conda\envs\rockmapper_torch',
            r'Z:\conda\envs\rockmapper', r'Z:\conda\envs\unrelated']}
        results = [
            info,
            [{'name': 'pingmapper', 'version': '1'}],
            [{'name': 'rockmapper', 'version': '2'}],
            [{'name': 'other', 'version': '1'}],
        ]
        with mock.patch.dict(environments.os.environ, {'CONDA_EXE': 'conda'}), \
                mock.patch.object(environments, '_run_json', side_effect=results) as run:
            conda, root, found, warnings = environments.discover()
        self.assertEqual(conda, 'conda')
        self.assertEqual(root, info['root_prefix'])
        self.assertEqual(found['pingmapper'], [(info['envs'][0], '1')])
        self.assertEqual(found['rockmapper'], [(info['envs'][1], '2')])
        self.assertFalse(warnings)
        self.assertEqual(run.call_count, 4)

    def test_bad_utility_environment_does_not_hide_other_utility(self):
        info = {'root_prefix': r'Z:\conda', 'envs': [
            r'Z:\conda\envs\ping', r'Z:\conda\envs\rockmapper_torch']}
        with mock.patch.dict(environments.os.environ, {'CONDA_EXE': 'conda'}), \
                mock.patch.object(environments, '_run_json', side_effect=[
                    info, OSError('broken environment'),
                    [{'name': 'rockmapper', 'version': '2'}]]):
            _, _, found, warnings = environments.discover()
        self.assertEqual(found['rockmapper'], [(info['envs'][1], '2')])
        self.assertEqual(found['pingmapper'], [])
        self.assertIn('broken environment', warnings[0])

    def test_missing_conda_and_bad_environment_data_are_reported(self):
        with mock.patch.dict(environments.os.environ, {}, clear=True), \
                mock.patch.object(environments.shutil, 'which', return_value=None):
            with self.assertRaisesRegex(RuntimeError, 'Conda was not found'):
                environments.discover()
        with mock.patch.dict(environments.os.environ, {'CONDA_EXE': 'conda'}), \
                mock.patch.object(environments, '_run_json', side_effect=json.JSONDecodeError('bad', '', 0)):
            with self.assertRaisesRegex(RuntimeError, 'Could not inspect'):
                environments.discover()


class WizardTest(unittest.TestCase):
    def run_wizard(self, versions, event):
        envs = {name: [(r'Z:\conda\envs\{}'.format(name), version)] if version else []
                for name, version in versions.items()}
        for name in ('pingmapper', 'rockmapper'):
            envs.setdefault(name, [])
        values = {name + '_env': '{} (v{})'.format(*items[0]) if items else ''
                  for name, items in envs.items()}
        with mock.patch.object(gui_wizard, 'discover',
                               return_value=('conda', r'Z:\conda', envs, [])), \
                mock.patch.object(gui_wizard, 'sg') as sg, \
                mock.patch.object(gui_wizard.subprocess, 'run') as run, \
                mock.patch.object(gui_wizard.time, 'sleep'):
            sg.WIN_CLOSED = None
            window = sg.Window.return_value
            window.read.side_effect = [(event, values), ('exit_pingwizard', {})]
            run.return_value.returncode = 0
            gui_wizard.wizard()
            buttons = {call.kwargs['key']: call.kwargs.get('disabled', False)
                       for call in sg.Button.call_args_list}
            return buttons, run.call_args_list, sg.popup_error.call_args_list, envs

    def test_independent_availability_and_launch(self):
        cases = (
            ({'pingmapper': '1'}, 'launch_pingmapper_gui', False, True, 'pingmapper'),
            ({'rockmapper': '1'}, 'launch_rockmapper_gui', True, False, 'rockmapper'),
            ({'pingmapper': '1', 'rockmapper': '2'}, 'launch_rockmapper_gui', False, False, 'rockmapper'),
            ({}, 'launch_rockmapper_gui', True, True, None),
        )
        for versions, event, pm_disabled, rm_disabled, module in cases:
            with self.subTest(versions=versions):
                buttons, calls, errors, envs = self.run_wizard(versions, event)
                self.assertEqual(buttons['launch_pingmapper_gui'], pm_disabled)
                self.assertEqual(buttons['launch_pingmapper_batch_gui'], pm_disabled)
                self.assertEqual(buttons['test'], pm_disabled)
                self.assertEqual(buttons['pinginstaller'], pm_disabled)
                self.assertEqual(buttons['launch_rockmapper_gui'], rm_disabled)
                if module:
                    self.assertEqual(calls[0].args[0], [
                        'conda', 'run', '--no-capture-output', '--prefix',
                        envs[module][0][0], 'python', '-m', module, 'gui'])
                    self.assertNotIn('PYTHONPATH', calls[0].kwargs['env'])
                    self.assertFalse(errors)
                else:
                    self.assertFalse(calls)
                    self.assertTrue(errors)

    def test_existing_pingmapper_batch_and_tests_launch_in_ping_environment(self):
        for event, argument in (('launch_pingmapper_batch_gui', 'gui_batch'),
                                ('test', 'test'), ('test_large', 'test_large'),
                                ('check_updates', 'check')):
            with self.subTest(event=event):
                _, calls, errors, envs = self.run_wizard({'pingmapper': '1'}, event)
                module = 'pinginstaller' if event == 'check_updates' else 'pingmapper'
                self.assertEqual(calls[0].args[0], [
                    'conda', 'run', '--no-capture-output', '--prefix',
                    envs['pingmapper'][0][0], 'python', '-m', module, argument])
                self.assertFalse(errors)

    def test_selected_rockmapper_environment_is_used(self):
        rock_envs = [(r'Z:\conda\envs\rockmapper_torch', '1'),
                     (r'Z:\conda\envs\rockmapper_torch_gpu', '2')]
        envs = {'pingmapper': [], 'rockmapper': rock_envs}
        values = {'rockmapper_env': '{} (v{})'.format(*rock_envs[1])}
        with mock.patch.object(gui_wizard, 'discover',
                               return_value=('conda', r'Z:\conda', envs, [])), \
                mock.patch.object(gui_wizard, 'sg') as sg, \
                mock.patch.object(gui_wizard.subprocess, 'run') as run, \
                mock.patch.object(gui_wizard.time, 'sleep'):
            sg.WIN_CLOSED = None
            sg.Window.return_value.read.side_effect = [
                ('launch_rockmapper_gui', values), ('exit_pingwizard', {})]
            run.return_value.returncode = 0
            gui_wizard.wizard()
        self.assertEqual(run.call_args.args[0][4], rock_envs[1][0])


if __name__ == '__main__':
    unittest.main()
