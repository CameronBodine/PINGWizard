import unittest
from unittest import mock

from pingwizard import gui_wizard


class UtilityDetectionTest(unittest.TestCase):
    def test_missing_utility_is_not_imported(self):
        with mock.patch.object(gui_wizard.importlib.util, 'find_spec', return_value=None), \
                mock.patch.object(gui_wizard.importlib, 'import_module') as import_module:
            self.assertIsNone(gui_wizard._utility_version('pingmapper'))
            import_module.assert_not_called()

    def test_installed_utility_version(self):
        version_module = mock.Mock(__version__='1.2.3')
        with mock.patch.object(gui_wizard.importlib.util, 'find_spec', return_value=object()), \
                mock.patch.object(gui_wizard.importlib, 'import_module', return_value=version_module):
            self.assertEqual(gui_wizard._utility_version('rockmapper'), '1.2.3')

    def test_broken_installed_utility_is_not_silently_ignored(self):
        with mock.patch.object(gui_wizard.importlib.util, 'find_spec', return_value=object()), \
                mock.patch.object(gui_wizard.importlib, 'import_module',
                                  side_effect=ModuleNotFoundError('missing dependency')):
            with self.assertRaisesRegex(ModuleNotFoundError, 'missing dependency'):
                gui_wizard._utility_version('pingmapper')


class WizardTest(unittest.TestCase):
    def run_wizard(self, versions, event):
        with mock.patch.object(gui_wizard, '_utility_version',
                               side_effect=lambda name: versions.get(name)), \
                mock.patch.object(gui_wizard, 'sg') as sg, \
                mock.patch.object(gui_wizard.subprocess, 'run') as run, \
                mock.patch.object(gui_wizard.time, 'sleep'):
            sg.WIN_CLOSED = None
            window = sg.Window.return_value
            window.read.side_effect = [(event, {}), ('exit_pingwizard', {})]
            run.return_value.returncode = 0
            gui_wizard.wizard()
            buttons = {call.kwargs['key']: call.kwargs.get('disabled', False)
                       for call in sg.Button.call_args_list}
            return buttons, run.call_args_list, sg.popup_error.call_args_list

    def test_independent_availability_and_launch(self):
        cases = (
            ({'pingmapper': '1'}, 'launch_pingmapper_gui', False, True, 'pingmapper'),
            ({'rockmapper': '1'}, 'launch_rockmapper_gui', True, False, 'rockmapper'),
            ({'pingmapper': '1', 'rockmapper': '2'}, 'launch_rockmapper_gui', False, False, 'rockmapper'),
            ({}, 'launch_rockmapper_gui', True, True, None),
        )
        for versions, event, pm_disabled, rm_disabled, module in cases:
            with self.subTest(versions=versions):
                buttons, calls, errors = self.run_wizard(versions, event)
                self.assertEqual(buttons['launch_pingmapper_gui'], pm_disabled)
                self.assertEqual(buttons['launch_pingmapper_batch_gui'], pm_disabled)
                self.assertEqual(buttons['test'], pm_disabled)
                self.assertEqual(buttons['pinginstaller'], pm_disabled)
                self.assertEqual(buttons['launch_rockmapper_gui'], rm_disabled)
                if module:
                    self.assertEqual(calls[0].args[0],
                                     [gui_wizard.sys.executable, '-m', module, 'gui'])
                    self.assertFalse(errors)
                else:
                    self.assertFalse(calls)
                    self.assertTrue(errors)

    def test_existing_pingmapper_batch_and_tests_launch(self):
        for event, argument in (('launch_pingmapper_batch_gui', 'gui_batch'),
                                ('test', 'test'), ('test_large', 'test_large')):
            with self.subTest(event=event):
                _, calls, errors = self.run_wizard({'pingmapper': '1'}, event)
                self.assertEqual(calls[0].args[0],
                                 [gui_wizard.sys.executable, '-m', 'pingmapper', argument])
                self.assertFalse(errors)


if __name__ == '__main__':
    unittest.main()
