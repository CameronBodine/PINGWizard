# PINGWizard
Light-weight interface for running PING ecosystem (PINGMapper, etc.)

- Launch PINGMapper (single or batch) and RockMapper from the wizard. Each utility is detected independently in the current Python environment; unavailable utilities are shown as not installed and their buttons are disabled.
- Activate the environment containing the desired utility, then run `python -m pingwizard`. Install PINGWizard in that same environment if necessary.
- PINGMapper's test and update controls remain available when PINGMapper is installed. RockMapper does not currently provide equivalent test commands; follow its installation instructions for updates.
- Update flow auto-updates `pinginstaller` in the base environment before applying PINGMapper updates, preventing nested env creation and ensuring the main `ping` environment stays current.

## Verbosity
- Default: Updates run with maximum verbosity (debug) when triggered from the wizard.
- Quiet mode: Set environment variable `PINGINSTALLER_VERBOSITY=quiet` before launching PINGWizard to suppress extra solver output, or use `python -m pinginstaller -q` when running from the terminal.

[![PyPI - Version](https://img.shields.io/pypi/v/pingwizard?style=flat-square&label=Latest%20Version%20(PyPi))](https://pypi.org/project/pingwizard/)
