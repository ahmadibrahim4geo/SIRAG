"""Run LRA acceptance on the current operating system against an installed local toolchain."""
import argparse
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def run(bundles):
    node = shutil.which('node')
    if not node:
        raise RuntimeError('Node is not available in the current execution environment')
    test_root = ROOT / 'integrations' / 'literature-review-assistant' / 'tests'
    tests = sorted(test_root.glob('*.test.mjs'))
    if not tests:
        raise RuntimeError('LRA test sources are missing')
    print(f'{platform.system()} {platform.machine()} / Python {platform.python_version()}',flush=True)
    environment = {**os.environ,'LRA_PYTHON':sys.executable,'SIRAG_PYTHON':sys.executable,'PYTHONDONTWRITEBYTECODE':'1'}
    subprocess.run([node,'--test',*map(str,tests)],cwd=ROOT,env=environment,check=True)
    subprocess.run([sys.executable,'-B',str(ROOT/'scripts'/'check_lra_bundles.py'),str(bundles.resolve())],
                   cwd=ROOT,env=environment,check=True)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle_directory',type=Path)
    run(parser.parse_args().bundle_directory)
