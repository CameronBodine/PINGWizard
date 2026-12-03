
import sys, os
import tempfile
import time
import subprocess
import webbrowser
from pingwizard.version import __version__ as pwversion
from pingwizard.environments import discover, command

import FreeSimpleGUI as sg

# Script directory
# Add 'pingmapper' to the path, may not need after pypi package...
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PACKAGE_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.append(PACKAGE_DIR)

# Logo's
env_dir = os.environ.get('CONDA_PREFIX', sys.prefix)
pingmapper_logo_name = "PINGMapper_Logo_small.png"
pingmapper_logo = os.path.join(env_dir, 'pingmapper_config', pingmapper_logo_name)
if not os.path.isfile(pingmapper_logo):
    pingmapper_logo = os.path.join(SCRIPT_DIR, "assets", pingmapper_logo_name)
rockmapper_logo = os.path.join(SCRIPT_DIR, "assets", "RockMapper_Logo.png")
ghostvision_logo = os.path.join(SCRIPT_DIR, "assets", "GhostVision_Logo.png")
def _start_installer(conda, conda_base, utility):
    if utility not in ('pingmapper', 'rockmapper', 'ghostvision'):
        raise ValueError('Unsupported utility: {}'.format(utility))
    child_env = os.environ.copy()
    child_env.pop('PYTHONPATH', None)
    child_env.pop('PYTHONHOME', None)
    args = [] if utility == 'pingmapper' else [utility]
    batch_file = None
    try:
        if os.name != 'nt':
            subprocess.Popen(
                ['/bin/sh', '-c',
                 'while kill -0 "$1" 2>/dev/null; do sleep 0.2; done; shift; exec "$@"',
                 'pingwizard-installer', str(os.getpid()),
                 *command(conda, conda_base, 'pinginstaller', args)],
                env=child_env, start_new_session=True)
            return

        conda_bat = os.path.join(conda_base, 'condabin', 'conda.bat').replace('%', '%%')
        with tempfile.NamedTemporaryFile(mode='w', suffix='.bat', encoding='utf-8',
                                         delete=False) as file:
            batch_file = file.name
            file.write('''@echo off
chcp 65001 >nul
echo Waiting for PINGWizard to close...
:wait_for_pingwizard
tasklist /FI "PID eq {pid}" /FO CSV /NH 2>nul | find ",""{pid}""," >nul
if not errorlevel 1 (
    ping -n 2 127.0.0.1 >nul
    goto wait_for_pingwizard
)
call "{}" activate base
if errorlevel 1 (
    echo Failed to activate the base environment.
    pause
    del "%~f0"
    exit /b 1
)
python -m pinginstaller {}
if errorlevel 1 (
    echo Installation failed. See the messages above.
) else (
    echo Installation finished.
)
pause
del "%~f0"
'''.format(conda_bat, ' '.join(args), pid=os.getpid()))
        subprocess.Popen(
            [os.environ.get('COMSPEC', 'cmd.exe'), '/c', batch_file],
            env=child_env, creationflags=subprocess.CREATE_NEW_CONSOLE)
    except OSError:
        if batch_file and os.path.exists(batch_file):
            os.remove(batch_file)
        raise


def wizard():

    print("Welcome to the PING Wizard!")
    try:
        conda, conda_base, environments, warnings = discover()
    except RuntimeError as exc:
        sg.popup_error(str(exc), title='PING Wizard')
        return
    if warnings:
        sg.popup_error('Some environments could not be inspected:\n\n{}'.format(
            '\n'.join(warnings)), title='PING Wizard')
    pm_envs = environments['pingmapper']
    rm_envs = environments['rockmapper']
    gv_envs = environments['ghostvision']
    pmversion = pm_envs[0][1] if pm_envs else None
    rmversion = rm_envs[0][1] if rm_envs else None
    gvversion = gv_envs[0][1] if gv_envs else None
    rm_env_names = {os.path.basename(os.path.normpath(prefix)).lower()
                    for prefix, version in rm_envs}
    rm_standard_installed = bool(rm_env_names & {'rockmapper', 'rockmapper_torch'})
    pm_choices = {'{} (v{})'.format(prefix, version): prefix for prefix, version in pm_envs}
    rm_choices = {'{} (v{})'.format(prefix, version): prefix for prefix, version in rm_envs}
    gv_choices = {'{} (v{})'.format(prefix, version): prefix for prefix, version in gv_envs}

    # Default to debug verbosity for installer runs unless explicitly overridden
    if 'PINGINSTALLER_VERBOSITY' not in os.environ:
        os.environ['PINGINSTALLER_VERBOSITY'] = 'debug'

    ##########################
    # Define the layout blocks

    # Title #
    title = sg.Text("PING Wizard", font=("Helvetica", 24), justification="center", size=(25, 1))
    version = sg.Text("ver. {}".format(pwversion), font=("Helvetica", 8), justification="center", size=(75, 1))

    # PINGMapper #
    ## Title
    pm_title = sg.Text("PINGMapper", font=("Helvetica", 16), justification="center")
    
    ## Description
    pm_desc = sg.Text("PINGMapper ({}) - Open-source interface for processing recreation-grade side scan sonar datasets and reproducibly mapping benthic habitat.".format(
        'installed' if pmversion is not None else 'not installed'),
        font=("Helvetica", 10), justification="left", size=(30, 5))

    ##############
    # PINGMapper #
    ##############
    
    ## Logo
    pm_logo = sg.Image(pingmapper_logo, size=(200, 120))

    ## Launch GUI Buttons
    pm_gui_text = sg.Text("Process\nSonar Log", font=("Helvetica", 10, "bold"), size=(11, 2))
    pm_gui_btn = sg.Button("Single Log", key="launch_pingmapper_gui", button_color="green", size=(10, 2), disabled=pmversion is None)
    pm_batch_gui_btn = sg.Button("Batch\nSonar Logs", key="launch_pingmapper_batch_gui", button_color="darkgreen", size=(10, 2), disabled=pmversion is None)
    pm_mosaic_text = sg.Text("Merge\nMosaics", font=("Helvetica", 10, "bold"), size=(11, 2))
    pm_mosaic_btn = sg.Button("Merge\nMosaics", key="launch_pingmapper_mosaic",
                              button_color="green", size=(10, 2), disabled=pmversion is None,
                              tooltip="Merge existing sonar mosaics from multiple recordings using a batch folder or manifest.")

    ## Test Buttons
    pm_test_text = sg.Text("Test\nPINGMapper", font=("Helvetica", 10, "bold"),size=(11, 2))
    pm_test_single_btn = sg.Button("Small\nDataset", key="test", button_color="navy", size=(10, 2), disabled=pmversion is None)
    pm_test_batch_btn = sg.Button("Large\nDataset", key="test_large", size=(10, 2), disabled=pmversion is None)

    ## Update Installation Buttons
    pm_install_text = sg.Text("Install /\nUpdate", font=("Helvetica", 10, "bold"),size=(11, 2))
    pm_install_btn = sg.Button("Update" if pmversion is not None else "Install",
                               key="pinginstaller", button_color="darkorange", size=(10, 2))
    pm_check_btn = sg.Button("Check for Updates", key="check_updates", button_color="grey", size=(10, 2), disabled=pmversion is None)

    
    ##############
    # RockMapper #
    ##############
    
    rm_desc = sg.Text("RockMapper ({}) - Predict and map rocky substrate from side-scan sonar mosaics.".format(
        'installed' if rmversion is not None else 'not installed'),
        font=("Helvetica", 10), justification="left", size=(30, 5))
    rm_logo = sg.Image(rockmapper_logo, subsample=3)
    rm_gui_text = sg.Text("Map\nSubstrate", font=("Helvetica", 10, "bold"), size=(11, 2))
    rm_gui_btn = sg.Button("RockMapper", key="launch_rockmapper_gui",
                           button_color="green", size=(10, 2), disabled=rmversion is None)
    rm_install_btn = sg.Button("Update" if rm_standard_installed else "Install",
                               key="install_rockmapper",
                               button_color="darkorange", size=(10, 2))

    gv_desc = sg.Text(
        "GhostVision ({}) - Detect and map derelict crab pots from side-scan sonar."
        .format('installed' if gvversion is not None else 'not installed'),
        font=("Helvetica", 10), justification="left", size=(30, 5))
    gv_logo = (sg.Image(ghostvision_logo) if os.path.isfile(ghostvision_logo)
               else sg.Text(""))
    gv_gui_btn = sg.Button("GhostVision", key="launch_ghostvision_gui",
                           button_color="green", size=(12, 2), disabled=gvversion is None)
    gv_download_btn = sg.Button("Download\nModel", key="ghostvision_download",
                                size=(12, 2), disabled=gvversion is None)
    gv_install_btn = sg.Button("Update CPU" if gvversion is not None else "Install CPU",
                               key="install_ghostvision",
                               button_color="darkorange", size=(12, 2))


    #############
    # Exit Button
    exit_btn = sg.Button("Quit", key="exit_pingwizard", font=("Helvetica", 12, "bold"), button_color="darkred", size=(10, 1))

    # Splash + utility selector #
    ecosystem_url = "https://github.com/PINGEcosystem"
    placeholder = "Select a utility..."
    utilities = [("PINGMapper", pmversion is not None, 'pm'),
                 ("RockMapper", rmversion is not None, 'rm'),
                 ("GhostVision", gvversion is not None, 'gv')]
    utility_keys = {}
    utility_choices = [placeholder]
    for installed in (True, False):
        for name, is_installed, panel in utilities:
            if is_installed == installed:
                label = "{} ({})".format(name, 'installed' if installed else 'not installed')
                utility_keys[label] = panel
                utility_choices.append(label)

    splash_logo_path = os.path.join(SCRIPT_DIR, "assets", "PINGWizard_Logo.png")
    splash_logo = (sg.Image(splash_logo_path) if os.path.isfile(splash_logo_path)
                   else sg.Text("PW", font=("Helvetica", 48, "bold"), justification="center"))
    splash = [
        [sg.Push(), splash_logo, sg.Push()],
        [sg.Push(), sg.Text("" \
        "The Gateway to the", font=("Helvetica", 14)),
         sg.Text("PING Ecosystem", font=("Helvetica", 14, "underline"),
                 text_color="blue", enable_events=True, key="-ECOSYSTEM_LINK-",
                 tooltip=ecosystem_url),
         sg.Push()],
    ]
    selector = [sg.Text("Utility:", size=(11, 1)),
                sg.Combo(utility_choices, default_value=placeholder, key="utility_select",
                         readonly=True, enable_events=True, size=(50, 1))]

    pm_panel = [
        [pm_logo, pm_desc],
        [sg.Text('Environment:', size=(11, 1)),
         sg.Combo(list(pm_choices),
                  default_value=next(iter(pm_choices), ''),
                  key='pingmapper_env', readonly=True, size=(50, 1),
                  disabled=not pm_envs)],
        # [pm_title],
        # [pm_desc],
        [pm_gui_text, sg.VerticalSeparator(), pm_gui_btn, pm_batch_gui_btn],
        [pm_mosaic_text, sg.VerticalSeparator(), pm_mosaic_btn],
        [pm_test_text, sg.VerticalSeparator(), pm_test_single_btn, pm_test_batch_btn],
        [pm_install_text, sg.VerticalSeparator(), pm_install_btn, pm_check_btn],
    ]
    rm_panel = [
        [rm_logo, rm_desc],
        [sg.Text('Environment:', size=(11, 1)),
         sg.Combo(list(rm_choices),
                  default_value=next(iter(rm_choices), ''),
                  key='rockmapper_env', readonly=True, size=(50, 1),
                  disabled=not rm_envs)],
        [rm_gui_text, sg.VerticalSeparator(), rm_gui_btn, rm_install_btn],
    ]
    gv_panel = [
        [gv_logo, gv_desc],
        [sg.Text('Environment:', size=(11, 1)),
         sg.Combo(list(gv_choices),
                  default_value=next(iter(gv_choices), ''),
                  key='ghostvision_env', readonly=True, size=(50, 1),
                  disabled=not gv_envs)],
        [gv_gui_btn, gv_download_btn, gv_install_btn],
    ]

    layout = [
        [title],
        [version],
        [sg.HorizontalSeparator()],
        [sg.Push(), sg.pin(sg.Column(splash, key="panel_splash")), sg.Push()],
        selector,
        [sg.HorizontalSeparator()],
        [sg.pin(sg.Column(pm_panel, key="panel_pm", visible=False))],
        [sg.pin(sg.Column(rm_panel, key="panel_rm", visible=False))],
        [sg.pin(sg.Column(gv_panel, key="panel_gv", visible=False))],
        [sg.HorizontalSeparator()],
        [exit_btn],
    ]



    layout2 =[[sg.Column(layout,  vertical_scroll_only=True, size_subsample_height=1, expand_x=True, expand_y=True)]]
    window = sg.Window('PING Wizard', layout=layout2, resizable=True, finalize=True)
    pre_minimize_state = {'state': 'normal'}

    def _minimize_wizard(win):
        # Force a repaint before blocking on subprocess so minimize is visible.
        try:
            win.refresh()
        except Exception:
            pass

        try:
            pre_minimize_state['state'] = win.TKroot.state()
        except Exception:
            pre_minimize_state['state'] = 'normal'

        try:
            win.minimize()
        except Exception:
            try:
                win.TKroot.iconify()
            except Exception:
                win.Disappear()

        # Give the window manager a moment to process minimize events.
        time.sleep(0.1)

    def _restore_wizard(win):
        restored = False
        try:
            win.TKroot.deiconify()
            win.Reappear()
            win.TKroot.lift()
            win.TKroot.focus_force()
            restored = True
        except Exception:
            pass

        if not restored:
            try:
                win.normal()
                restored = True
            except Exception:
                pass

        if not restored:
            try:
                win.Reappear()
            except Exception:
                pass

        try:
            win.refresh()
        except Exception:
            pass


    #################
    # Open the wizard
    while True:
        read_result = window.read()
        if read_result is None:
            break
        event, values = read_result
        if event in (sg.WIN_CLOSED, "exit_pingwizard", "Submit"):
            break

        if event == "-ECOSYSTEM_LINK-":
            webbrowser.open(ecosystem_url)
            continue
        if event == "utility_select":
            selected = utility_keys.get(values["utility_select"])
            window["panel_splash"].update(visible=selected is None)
            window["panel_pm"].update(visible=selected == 'pm')
            window["panel_rm"].update(visible=selected == 'rm')
            window["panel_gv"].update(visible=selected == 'gv')
            window.refresh()
            continue

        module_name = None
        module_args = []

        if (event in ("launch_pingmapper_gui", "launch_pingmapper_batch_gui", "launch_pingmapper_mosaic",
                      "test", "test_large", "check_updates")
                and pmversion is None):
            sg.popup_error("PINGMapper was not found in a supported Conda environment.")
            continue
        if event == "launch_rockmapper_gui" and rmversion is None:
            sg.popup_error("RockMapper was not found in a supported Conda environment.")
            continue
        if event in ("launch_ghostvision_gui", "ghostvision_download") and gvversion is None:
            sg.popup_error("GhostVision was not found in a supported Conda environment.")
            continue

        # Launch PINGMapper GUI
        if event == "launch_pingmapper_gui":
            print("Launching PINGMapper GUI...")
            # Set the arguments for the PINGMapper GUI
            module_name = "pingmapper"
            module_args = ["gui"]

        elif event == "launch_pingmapper_batch_gui":
            print("Launching PINGMapper Batch GUI...")
            # Set the arguments for the PINGMapper Batch GUI
            module_name = "pingmapper"
            module_args = ["gui_batch"]

        elif event == "launch_pingmapper_mosaic":
            print("Launching PINGMapper mosaic merge GUI...")
            module_name = "pingmapper.main_mosaic"

        elif event == "launch_rockmapper_gui":
            print("Launching RockMapper GUI...")
            module_name = "rockmapper"
            module_args = ["gui"]

        elif event in ("launch_ghostvision_gui", "ghostvision_download"):
            print("Launching GhostVision...")
            module_name = "ghostvision"
            module_args = ["rf-download"] if event == "ghostvision_download" else []

        elif event == "test":
            print("Testing PINGMapper...")
            # Set the arguments for the PINGMapper GUI
            module_name = "pingmapper"
            module_args = ["test"]

        elif event == "test_large":
            print("Testing PINGMapper Batch...")
            # Set the arguments for the PINGMapper Batch GUI
            module_name = "pingmapper"
            module_args = ["test_large"]

        elif event in ("pinginstaller", "install_rockmapper", "install_ghostvision"):
            utility, target = {
                'pinginstaller': ('pingmapper', 'ping'),
                'install_rockmapper': ('rockmapper', 'rockmapper_torch'),
                'install_ghostvision': ('ghostvision', 'ghostvision, CPU'),
            }[event]
            output = ('a new console window' if os.name == 'nt'
                      else 'the terminal used to launch PINGWizard')
            answer = sg.popup_yes_no(
                'Run PINGInstaller for {} ({})?\n\n'
                'An existing environment may be updated with --prune, removing packages '
                'not in its environment file. PINGWizard will close; follow progress in {}.'
                .format(utility, target, output), title='Confirm installation')
            if answer != 'Yes':
                continue
            try:
                _start_installer(conda, conda_base, utility)
            except (OSError, ValueError) as exc:
                sg.popup_error('Could not start PINGInstaller: {}'.format(exc),
                               title='PING Wizard')
                continue
            print('PINGInstaller started for {}. Closing PINGWizard.'.format(utility))
            break

        elif event == "check_updates":
            print("Checking for updates...")
            # Set the arguments for the PINGMapper Batch GUI
            module_name = "pinginstaller"
            module_args = ["check"]

        # Ignore non-launch events so the wizard does not re-minimize/relaunch unexpectedly.
        if module_name is None:
            continue

        _minimize_wizard(window)
        try:
            # Run the selected module in a child process to avoid GUI state conflicts.
            if module_name == 'rockmapper':
                prefix = rm_choices[values['rockmapper_env']]
            elif module_name == 'ghostvision':
                prefix = gv_choices[values['ghostvision_env']]
            else:
                prefix = pm_choices[values['pingmapper_env']]
            cmd = command(conda, prefix, module_name, module_args)
            child_env = os.environ.copy()
            child_env.pop('PYTHONPATH', None)
            child_env.pop('PYTHONHOME', None)
            result = subprocess.run(cmd, env=child_env)
            if result.returncode != 0:
                print(f"Warning: {module_name} exited with code {result.returncode}")
                sg.popup_error("{} exited with code {}. See the terminal for details.".format(
                    module_name, result.returncode), title="PING Wizard")
        except OSError as exc:
            sg.popup_error("Could not launch {}: {}".format(module_name, exc), title="PING Wizard")
        finally:
            time.sleep(1)
            _restore_wizard(window)

    window.close()

if __name__ == "__main__":

    wizard()