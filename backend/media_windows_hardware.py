"""Native Windows observations. Missing WDDM counters remain unknown."""
import json
import os
import subprocess
from .runtime import resource_root


def measure(pid=None, *, cpu=False):
    if os.name != 'nt':
        return None
    root = resource_root()
    executable = next((p for p in (root/'media/central-media-hardware.exe',
                       root/'work/media-runtime/central-media-hardware.exe') if p.is_file()), None)
    if executable is None:
        return None
    args = [str(executable)]
    if cpu:
        args.append('--cpu')
    elif pid is not None:
        args.extend(['--pid', str(int(pid))])
    try:
        result = subprocess.run(args, capture_output=True, timeout=3, check=True,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        return json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
