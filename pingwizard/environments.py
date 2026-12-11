"""Discover and launch utilities in their Conda environments."""

import json
import os
import shutil
import subprocess


ENVIRONMENT_NAMES = {
    'pingmapper': ('ping',),
    'rockmapper': ('rockmapper_torch', 'rockmapper', 'rockmapper_torch_gpu'),
    'ghostvision': ('ghostvision',),
}


def _run_json(args):
    result = subprocess.run(args, capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def discover():
    conda = os.environ.get('CONDA_EXE') or shutil.which('conda')
    if not conda:
        raise RuntimeError('Conda was not found. Start PINGWizard from a Conda environment.')
    try:
        info = _run_json([conda, 'info', '--json'])
        root_prefix = info['root_prefix']
        prefixes = info['envs']
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError) as exc:
        raise RuntimeError('Could not inspect Conda environments: {}'.format(exc)) from exc
    environments = {name: [] for name in ENVIRONMENT_NAMES}
    warnings = []
    for prefix in prefixes:
        env_name = os.path.basename(os.path.normpath(prefix)).lower()
        utilities = [name for name, candidates in ENVIRONMENT_NAMES.items()
                     if env_name in candidates]
        if not utilities:
            continue
        try:
            packages = _run_json([conda, 'list', '--json', '--prefix', prefix])
            versions = {package['name'].lower(): package['version'] for package in packages}
        except (OSError, subprocess.CalledProcessError, ValueError, KeyError) as exc:
            detail = getattr(exc, 'stderr', None) or str(exc)
            warnings.append('{}: {}'.format(prefix, detail.strip()))
            continue
        for name in utilities:
            if name in versions:
                environments[name].append((prefix, versions[name]))
    for name, candidates in environments.items():
        candidates.sort(key=lambda item: ENVIRONMENT_NAMES[name].index(
            os.path.basename(os.path.normpath(item[0])).lower()))
    return conda, root_prefix, environments, warnings


def command(conda, prefix, module, args):
    cmd = [conda, 'run']
    # mamba 2.x `run` rejects --no-capture-output
    if 'mamba' not in os.path.basename(conda).lower():
        cmd.append('--no-capture-output')
    return cmd + ['--prefix', prefix, 'python', '-m', module, *args]
