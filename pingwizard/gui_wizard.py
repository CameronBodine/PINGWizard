
import sys, os
import time
import subprocess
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
    pmversion = pm_envs[0][1] if pm_envs else None
    rmversion = rm_envs[0][1] if rm_envs else None
    pm_choices = {'{} (v{})'.format(prefix, version): prefix for prefix, version in pm_envs}
    rm_choices = {'{} (v{})'.format(prefix, version): prefix for prefix, version in rm_envs}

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

    ## Logo
    pm_logo = sg.Image(pingmapper_logo, size=(200, 120))

    ## Launch GUI Buttons
    pm_gui_text = sg.Text("Process\nSonar Log", font=("Helvetica", 10, "bold"), size=(11, 2))
    pm_gui_btn = sg.Button("Single Log", key="launch_pingmapper_gui", button_color="green", size=(10, 2), disabled=pmversion is None)
    pm_batch_gui_btn = sg.Button("Batch\nSonar Logs", key="launch_pingmapper_batch_gui", button_color="darkgreen", size=(10, 2), disabled=pmversion is None)

    ## Test Buttons
    pm_test_text = sg.Text("Test\nPINGMapper", font=("Helvetica", 10, "bold"),size=(11, 2))
    pm_test_single_btn = sg.Button("Small\nDataset", key="test", button_color="navy", size=(10, 2), disabled=pmversion is None)
    pm_test_batch_btn = sg.Button("Large\nDataset", key="test_large", size=(10, 2), disabled=pmversion is None)

    ## Update Installation Buttons
    pm_install_text = sg.Text("Update\nPINGMapper", font=("Helvetica", 10, "bold"),size=(11, 2))
    pm_install_btn = sg.Button("Update", key="pinginstaller", button_color="darkorange", size=(10, 2), disabled=pmversion is None)
    pm_check_btn = sg.Button("Check for Updates", key="check_updates", button_color="grey", size=(10, 2), disabled=pmversion is None)

    rm_desc = sg.Text("RockMapper ({}) - Predict and map rocky substrate from side-scan sonar mosaics.".format(
        'installed' if rmversion is not None else 'not installed'),
        font=("Helvetica", 10), justification="left", size=(30, 5))
    rm_logo = sg.Image(rockmapper_logo, subsample=3)
    rm_gui_text = sg.Text("Map\nSubstrate", font=("Helvetica", 10, "bold"), size=(11, 2))
    rm_gui_btn = sg.Button("RockMapper", key="launch_rockmapper_gui",
                           button_color="green", size=(10, 2), disabled=rmversion is None)


    #############
    # Exit Button
    exit_btn = sg.Button("Quit", key="exit_pingwizard", font=("Helvetica", 12, "bold"), button_color="darkred", size=(10, 1))

    layout = [
        [title],
        [version],
        [sg.HorizontalSeparator()],
        [sg.HorizontalSeparator()],
        [pm_logo, pm_desc],
        [sg.Text('Environment:', size=(11, 1)),
         sg.Combo(list(pm_choices),
                  default_value=next(iter(pm_choices), ''),
                  key='pingmapper_env', readonly=True, size=(50, 1),
                  disabled=not pm_envs)],
        # [pm_title],
        # [pm_desc],
        [pm_gui_text, sg.VerticalSeparator(), pm_gui_btn, pm_batch_gui_btn],
        [pm_test_text, sg.VerticalSeparator(), pm_test_single_btn, pm_test_batch_btn],
        [pm_install_text, sg.VerticalSeparator(), pm_install_btn, pm_check_btn],
        [sg.HorizontalSeparator()],
        [rm_logo, rm_desc],
        [sg.Text('Environment:', size=(11, 1)),
         sg.Combo(list(rm_choices),
                  default_value=next(iter(rm_choices), ''),
                  key='rockmapper_env', readonly=True, size=(50, 1),
                  disabled=not rm_envs)],
        [rm_gui_text, sg.VerticalSeparator(), rm_gui_btn],
        [sg.HorizontalSeparator()],
        [sg.HorizontalSeparator()],
        [exit_btn],
    ]


    layout2 =[[sg.Column(layout, scrollable=True,  vertical_scroll_only=True, size_subsample_height=1)]]
    window = sg.Window('PING Wizard', layout2, resizable=True, finalize=True)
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

        module_name = None
        module_args = []

        if (event in ("launch_pingmapper_gui", "launch_pingmapper_batch_gui",
                      "test", "test_large", "pinginstaller", "check_updates")
                and pmversion is None):
            sg.popup_error("PINGMapper was not found in a supported Conda environment.")
            continue
        if event == "launch_rockmapper_gui" and rmversion is None:
            sg.popup_error("RockMapper was not found in a supported Conda environment.")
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

        elif event == "launch_rockmapper_gui":
            print("Launching RockMapper GUI...")
            module_name = "rockmapper"
            module_args = ["gui"]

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

        elif event == "pinginstaller":
            # Launch installer in a new window from base environment
            # The ping environment must be closed to allow updates to proceed
            print("\nStarting PINGMapper update...")
            print("A new window will open to run the installer from base.")
            print("The wizard will close to release environment locks.")
            
            import tempfile
            
            # Create a temporary batch file to run the installer in a new window
            with tempfile.NamedTemporaryFile(mode='w', suffix='.bat', delete=False) as f:
                f.write(f'''@echo off
setlocal enabledelayedexpansion
cd /d "{conda_base}"
call "{conda_base}\\condabin\\conda.bat" activate base
if errorlevel 1 (
    echo Failed to activate base environment
    pause
    exit /b 1
)
python -m pinginstaller
pause
''')
                batch_file = f.name
            
            # Launch the batch file in a new window
            try:
                # Use 'start' command to open in a new console window
                subprocess.Popen(['cmd', '/c', 'start', 'cmd', '/k', batch_file])
                print("Installer window launched successfully.")
                print("Closing PINGWizard in 2 seconds...")
                
                time.sleep(2)  # Brief delay to ensure window opens
                break  # Exit the wizard loop to close the application
            except Exception as e:
                print(f"Error launching installer: {e}")
                print(f"Attempted to run: {batch_file}")
                print("Please run 'python -m pinginstaller' manually from base environment.")
                try:
                    os.remove(batch_file)
                except:
                    pass
                continue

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
            prefix = (rm_choices[values['rockmapper_env']] if module_name == 'rockmapper'
                      else pm_choices[values['pingmapper_env']])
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