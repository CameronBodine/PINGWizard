# PINGWizard
Light-weight interface for running PING ecosystem (PINGMapper, etc.)

- Launch PINGMapper (single or batch) and RockMapper from the dedicated `pingwizard` environment. PINGInstaller creates or updates this environment when installing either utility.
- Run `conda activate pingwizard` followed by `python -m pingwizard`, or use the shortcut created by PINGInstaller.
- The wizard discovers PINGMapper in `ping` and RockMapper in `rockmapper_torch`, `rockmapper`, or `rockmapper_torch_gpu`. It launches each utility in its own environment. If multiple RockMapper environments exist, select one in the wizard. Missing utilities are disabled.
- PINGMapper's test and update controls remain available when PINGMapper is installed. RockMapper does not currently provide equivalent test commands; follow its installation instructions for updates.
- PINGMapper updates are launched from the base environment rather than the utility environment.

## Verbosity
- Default: Updates run with maximum verbosity (debug) when triggered from the wizard.
- Quiet mode: Set environment variable `PINGINSTALLER_VERBOSITY=quiet` before launching PINGWizard to suppress extra solver output, or use `python -m pinginstaller -q` when running from the terminal.

[![PyPI - Version](https://img.shields.io/pypi/v/pingwizard?style=flat-square&label=Latest%20Version%20(PyPi))](https://pypi.org/project/pingwizard/)
