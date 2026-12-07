"""Official runner: python -m tests [<level>|all|<level>.<module>]."""
import sys

from tests.support.harness import BROWSER_SUITES, SUITES, env_error, playwright_ready, run_suite


def main(argv):
    target = argv[1] if len(argv) > 1 else 'http'
    if '.' in target:
        return run_suite(None, ['tests.' + target], write=False)
    if target not in SUITES and target not in ('http', 'all'):
        print(f'unknown target: {target}')
        return 2
    suites = list(SUITES) if target == 'all' else (
        ['unit', 'integration', 'system'] if target == 'http' else [target])
    if any(name in BROWSER_SUITES for name in suites) and not playwright_ready():
        return env_error()
    code = 0
    for suite in suites:
        code = max(code, run_suite(suite, SUITES[suite]))
    return code


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
