# PINGWizard
[![PyPI - Version](https://img.shields.io/pypi/v/pingwizard?style=flat-square&label=Latest%20Version%20(PyPi))](https://pypi.org/project/pingwizard/)

![PINGMapper_Logo](https://github.com/CameronBodine/PINGWizard/blob/main/pingwizard/assets/PINGWizard_Gemini_Generated_Image_5nxm125nxm125nxm.jpg?raw=true)

Light-weight interface for running PING ecosystem (PINGMapper, etc.)

- Launch PINGMapper (single or batch), RockMapper, and GhostVision from the dedicated `pingwizard` environment. PINGInstaller creates or updates this environment from [`pingwizard/conda/pingwizard.yml`](pingwizard/conda/pingwizard.yml) when installing PINGMapper or RockMapper.
- In the PINGMapper panel, **Merge Mosaics** opens the mosaic merge GUI for existing sonar mosaics from a batch folder or manifest. This requires a PINGMapper installation that includes `pingmapper.main_mosaic`.
- Run `conda activate pingwizard` followed by `python -m pingwizard`, or use the shortcut created by PINGInstaller.
- The wizard discovers PINGMapper in `ping`, RockMapper in `rockmapper_torch`, `rockmapper`, or `rockmapper_torch_gpu`, and GhostVision in `ghostvision`. It launches each utility in its own environment. If multiple RockMapper environments exist, select one in the wizard.
- If a utility is missing, use **Install** for PINGMapper or RockMapper. RockMapper uses a single Torch environment. The wizard asks for confirmation, then closes and starts PINGInstaller from the base environment. On Windows, progress appears in a new console; on other systems, see the terminal that launched PINGWizard. An existing target environment may be updated with `--prune`, which removes packages not in its environment file.
- For a missing GhostVision installation, **Install CPU** runs `pinginstaller ghostvision`; CPU inference is experimental. For GPU setup, see [GhostVision's installation instructions](https://github.com/PINGEcosystem/GhostVision#installation). Both installers target the `ghostvision` environment. GhostVision also offers **Download Model** for its Roboflow download utility.
- PINGMapper's test and update controls remain available when PINGMapper is installed. RockMapper does not currently provide equivalent test commands; follow its installation instructions for updates.
- PINGMapper updates are launched from the base environment rather than the utility environment.

## Verbosity
- Default: Updates run with maximum verbosity (debug) when triggered from the wizard.
- Quiet mode: Set environment variable `PINGINSTALLER_VERBOSITY=quiet` before launching PINGWizard to suppress extra solver output, or use `python -m pinginstaller -q` when running from the terminal.
