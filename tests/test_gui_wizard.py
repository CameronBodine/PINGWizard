import json
import os
import tempfile
import unittest
from unittest import mock

from pingwizard import environments, gui_wizard


class EnvironmentTest(unittest.TestCase):
    def test_discovers_ghostvision_package_in_its_environment(self):
        prefix = r'Z:\conda\envs\ghostvision'
        info = {'root_prefix': r'Z:\conda', 'envs': [prefix]}
        for packages, expected in (([{'name': 'ghostvision', 'version': '2'}],
                                    [(prefix, '2')]), ([], [])):
            with self.subTest(packages=packages), \
                    mock.patch.dict(environments.os.environ, {'CONDA_EXE': 'conda'}), \
                    mock.patch.object(environments, '_run_json', side_effect=[info, packages]):
                _, _, found, warnings = environments.discover()
            self.assertEqual(found['ghostvision'], expected)
            self.assertFalse(warnings)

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
    def test_startup_constructs_real_gui_elements(self):
        envs = {'pingmapper': [], 'rockmapper': [], 'ghostvision': []}
        with mock.patch.object(gui_wizard, 'discover',
                               return_value=('conda', r'Z:\conda', envs, [])), \
                mock.patch.object(gui_wizard.sg, 'Window') as window:
            window.return_value.read.return_value = ('exit_pingwizard', {})
            gui_wizard.wizard()
        window.assert_called_once()

    def run_wizard(self, versions, event):
        envs = {name: [(r'Z:\conda\envs\{}'.format(name), version)] if version else []
                for name, version in versions.items()}
        for name in ('pingmapper', 'rockmapper', 'ghostvision'):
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
                self.assertFalse(buttons['pinginstaller'])
                self.assertEqual(buttons['launch_rockmapper_gui'], rm_disabled)
                self.assertFalse(buttons['install_rockmapper'])
                self.assertNotIn('install_rockmapper_gpu', buttons)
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

    def test_mosaic_button_launches_gui_and_requires_pingmapper(self):
        event = 'launch_pingmapper_mosaic'
        buttons, calls, errors, envs = self.run_wizard({'pingmapper': '1'}, event)
        self.assertFalse(buttons[event])
        self.assertEqual(calls[0].args[0], [
            'conda', 'run', '--no-capture-output', '--prefix',
            envs['pingmapper'][0][0], 'python', '-m', 'pingmapper.main_mosaic'])
        self.assertFalse(errors)
        buttons, calls, errors, _ = self.run_wizard({}, event)
        self.assertTrue(buttons[event])
        self.assertFalse(calls)
        self.assertTrue(errors)

    def test_mosaic_button_tooltip_and_selected_environment(self):
        pm_envs = [(r'Z:\conda\envs\ping', '1'), (r'Z:\other\ping', '2')]
        envs = {'pingmapper': pm_envs, 'rockmapper': [], 'ghostvision': []}
        values = {'pingmapper_env': '{} (v{})'.format(*pm_envs[1])}
        with mock.patch.object(gui_wizard, 'discover',
                               return_value=('conda', r'Z:\conda', envs, [])), \
                mock.patch.object(gui_wizard, 'sg') as sg, \
                mock.patch.object(gui_wizard.subprocess, 'run') as run, \
                mock.patch.object(gui_wizard.time, 'sleep'):
            sg.WIN_CLOSED = None
            sg.Window.return_value.read.side_effect = [
                ('launch_pingmapper_mosaic', values), ('exit_pingwizard', {})]
            run.return_value.returncode = 0
            gui_wizard.wizard()
            button = next(call for call in sg.Button.call_args_list
                          if call.kwargs['key'] == 'launch_pingmapper_mosaic')
        self.assertIn('sonar mosaics', button.kwargs['tooltip'])
        self.assertEqual(run.call_args.args[0][4], pm_envs[1][0])

    def test_selected_rockmapper_environment_is_used(self):
        rock_envs = [(r'Z:\conda\envs\rockmapper_torch', '1'),
                     (r'Z:\conda\envs\rockmapper_torch_gpu', '2')]
        envs = {'pingmapper': [], 'rockmapper': rock_envs, 'ghostvision': []}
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

    def test_install_missing_utilities_requires_confirmation(self):
        for event, utility in (('pinginstaller', 'pingmapper'),
                               ('install_rockmapper', 'rockmapper'),
                               ('install_ghostvision', 'ghostvision')):
            for answer in ('Yes', 'No'):
                with self.subTest(event=event, answer=answer), \
                        mock.patch.object(gui_wizard, 'discover',
                                          return_value=('conda', r'Z:\conda',
                                                        {'pingmapper': [], 'rockmapper': [], 'ghostvision': []}, [])), \
                        mock.patch.object(gui_wizard, 'sg') as sg, \
                        mock.patch.object(gui_wizard, '_start_installer') as start:
                    sg.WIN_CLOSED = None
                    sg.popup_yes_no.return_value = answer
                    sg.Window.return_value.read.side_effect = [
                        (event, {}), ('exit_pingwizard', {})]
                    gui_wizard.wizard()
                    if answer == 'Yes':
                        start.assert_called_once_with('conda', r'Z:\conda', utility)
                    else:
                        start.assert_not_called()
                    self.assertIn('--prune', sg.popup_yes_no.call_args.args[0])
    def test_rockmapper_install_button_label(self):
        cases = (
            ([], 'Install'),
            ([('rockmapper_torch', '1')], 'Update'),
            ([('rockmapper', '1')], 'Update'),
            ([('rockmapper_torch_gpu', '2')], 'Install'),
            ([('rockmapper_torch', '1'), ('rockmapper_torch_gpu', '2')], 'Update'),
        )
        for variants, label in cases:
            with self.subTest(variants=variants):
                envs = {'pingmapper': [], 'ghostvision': [], 'rockmapper': [
                    (r'Z:\conda\envs\{}'.format(name), version) for name, version in variants]}
                with mock.patch.object(gui_wizard, 'discover',
                                       return_value=('conda', r'Z:\conda', envs, [])), \
                        mock.patch.object(gui_wizard, 'sg') as sg:
                    sg.WIN_CLOSED = None
                    sg.Window.return_value.read.return_value = ('exit_pingwizard', {})
                    gui_wizard.wizard()
                    button = next(call for call in sg.Button.call_args_list
                                  if call.kwargs['key'] == 'install_rockmapper')
                self.assertEqual(button.args[0], label)
                self.assertFalse(button.kwargs.get('disabled', False))

    def test_installer_start_failure_is_reported(self):
        with mock.patch.object(gui_wizard, 'discover',
                               return_value=('conda', r'Z:\conda',
                                             {'pingmapper': [], 'rockmapper': [], 'ghostvision': []}, [])), \
                mock.patch.object(gui_wizard, 'sg') as sg, \
                mock.patch.object(gui_wizard, '_start_installer',
                                  side_effect=OSError('cannot start')):
            sg.WIN_CLOSED = None
            sg.popup_yes_no.return_value = 'Yes'
            sg.Window.return_value.read.side_effect = [
                ('pinginstaller', {}), ('exit_pingwizard', {})]
            gui_wizard.wizard()
            self.assertIn('cannot start', sg.popup_error.call_args.args[0])

    def test_ghostvision_launch_and_model_download(self):
        for event, args in (('launch_ghostvision_gui', []),
                            ('ghostvision_download', ['rf-download'])):
            with self.subTest(event=event):
                buttons, calls, errors, envs = self.run_wizard({'ghostvision': '2'}, event)
                self.assertFalse(buttons[event])
                self.assertFalse(buttons['install_ghostvision'])
                self.assertEqual(calls[0].args[0], [
                    'conda', 'run', '--no-capture-output', '--prefix',
                    envs['ghostvision'][0][0], 'python', '-m', 'ghostvision', *args])
                self.assertFalse(errors)
                buttons, calls, errors, _ = self.run_wizard({}, event)
                self.assertTrue(buttons[event])
                self.assertFalse(buttons['install_ghostvision'])
                self.assertFalse(calls)
                self.assertTrue(errors)

    def test_ghostvision_selector_and_panel(self):
        envs = {'pingmapper': [], 'rockmapper': [],
                'ghostvision': [(r'Z:\conda\envs\ghostvision', '2')]}
        with mock.patch.object(gui_wizard, 'discover',
                               return_value=('conda', r'Z:\conda', envs, [])), \
                mock.patch.object(gui_wizard, 'sg') as sg:
            sg.WIN_CLOSED = None
            window = sg.Window.return_value
            panels = {name: mock.Mock() for name in ('panel_splash', 'panel_pm', 'panel_rm', 'panel_gv')}
            window.__getitem__.side_effect = panels.__getitem__
            window.read.side_effect = [
                ('utility_select', {'utility_select': 'GhostVision (installed)'}),
                ('utility_select', {'utility_select': 'PINGMapper (not installed)'}),
                ('exit_pingwizard', {})]
            gui_wizard.wizard()
            selector = next(call for call in sg.Combo.call_args_list
                            if call.kwargs.get('key') == 'utility_select')
            self.assertEqual(selector.args[0], ['Select a utility...', 'GhostVision (installed)',
                                               'PINGMapper (not installed)', 'RockMapper (not installed)'])
            self.assertEqual(panels['panel_gv'].update.call_args_list,
                             [mock.call(visible=True), mock.call(visible=False)])

    def test_ghostvision_install_button_updates_existing_installation(self):
        envs = {'pingmapper': [], 'rockmapper': [],
                'ghostvision': [(r'Z:\conda\envs\ghostvision', '2')]}
        with mock.patch.object(gui_wizard, 'discover',
                               return_value=('conda', r'Z:\conda', envs, [])), \
                mock.patch.object(gui_wizard, 'sg') as sg, \
                mock.patch.object(gui_wizard, '_start_installer') as start:
            sg.WIN_CLOSED = None
            sg.popup_yes_no.return_value = 'Yes'
            sg.Window.return_value.read.side_effect = [
                ('install_ghostvision', {}), ('exit_pingwizard', {})]
            gui_wizard.wizard()
            start.assert_called_once_with('conda', r'Z:\conda', 'ghostvision')
            button = next(call for call in sg.Button.call_args_list
                          if call.kwargs['key'] == 'install_ghostvision')
            self.assertEqual(button.args[0], 'Update CPU')


class InstallerLaunchTest(unittest.TestCase):
    def test_windows_batch_routes_to_correct_utility(self):
        original_named_temp = tempfile.NamedTemporaryFile
        for utility, expected in (('pingmapper', 'python -m pinginstaller \n'),
                                  ('rockmapper', 'python -m pinginstaller rockmapper\n'),
                                  ('ghostvision', 'python -m pinginstaller ghostvision\n')):
            with self.subTest(utility=utility), tempfile.TemporaryDirectory() as directory:
                def make_temp(*args, **kwargs):
                    return original_named_temp(*args, dir=directory, **kwargs)

                with mock.patch.object(gui_wizard.os, 'name', 'nt'), \
                        mock.patch.object(gui_wizard.tempfile, 'NamedTemporaryFile', side_effect=make_temp), \
                        mock.patch.object(gui_wizard.subprocess, 'CREATE_NEW_CONSOLE', 16, create=True), \
                        mock.patch.object(gui_wizard.subprocess, 'Popen') as popen:
                    gui_wizard._start_installer('conda', r'Z:\conda root', utility)
                batch = popen.call_args.args[0][2]
                with open(batch, encoding='utf-8') as file:
                    text = file.read().replace('\r\n', '\n')
                self.assertIn(expected, text)
                self.assertIn('tasklist /FI "PID eq', text)
                self.assertNotIn('powershell', text)
                self.assertIn('activate base', text)
                self.assertIn('del "%~f0"', text)
                self.assertEqual(popen.call_args.kwargs['creationflags'], 16)
                self.assertNotIn('PYTHONPATH', popen.call_args.kwargs['env'])

    def test_windows_start_failure_cleans_temporary_batch(self):
        original_named_temp = tempfile.NamedTemporaryFile
        with tempfile.TemporaryDirectory() as directory:
            def make_temp(*args, **kwargs):
                return original_named_temp(*args, dir=directory, **kwargs)

            with mock.patch.object(gui_wizard.os, 'name', 'nt'), \
                    mock.patch.object(gui_wizard.tempfile, 'NamedTemporaryFile', side_effect=make_temp), \
                    mock.patch.object(gui_wizard.subprocess, 'CREATE_NEW_CONSOLE', 16, create=True), \
                    mock.patch.object(gui_wizard.subprocess, 'Popen', side_effect=OSError('failed')):
                with self.assertRaisesRegex(OSError, 'failed'):
                    gui_wizard._start_installer('conda', r'Z:\conda', 'rockmapper')
            self.assertEqual(os.listdir(directory), [])

    def test_posix_starts_installer_from_base(self):
        for utility in ('pingmapper', 'rockmapper', 'ghostvision'):
            with self.subTest(utility=utility), \
                    mock.patch.object(gui_wizard.os, 'name', 'posix'), \
                    mock.patch.object(gui_wizard.os, 'getpid', return_value=12345), \
                    mock.patch.object(gui_wizard.subprocess, 'Popen') as popen:
                gui_wizard._start_installer('conda', '/conda/base', utility)
            self.assertEqual(popen.call_args.args[0], [
                '/bin/sh', '-c',
                'while kill -0 "$1" 2>/dev/null; do sleep 0.2; done; shift; exec "$@"',
                'pingwizard-installer', '12345',
                'conda', 'run', '--no-capture-output', '--prefix', '/conda/base',
                'python', '-m', 'pinginstaller', *([] if utility == 'pingmapper' else [utility])])
            self.assertTrue(popen.call_args.kwargs['start_new_session'])


if __name__ == '__main__':
    unittest.main()
