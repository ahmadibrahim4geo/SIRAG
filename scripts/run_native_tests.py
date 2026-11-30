"""Require optional fixtures to execute in the CI native job; never silently pass skips."""
import sys,unittest
from pathlib import Path
root=Path(__file__).resolve().parents[1]
suite=unittest.defaultTestLoader.discover(str(root/'tests'),pattern='test_*.py')
result=unittest.TextTestRunner(verbosity=2).run(suite)
if result.skipped:
    print('Native acceptance gate: skipped tests are not executed:',result.skipped,file=sys.stderr)
sys.exit(0 if result.wasSuccessful() and not result.skipped and result.testsRun>0 else 1)
