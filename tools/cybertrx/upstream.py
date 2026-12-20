"""Read public remote refs without modifying the checkout or contacting a car."""
import subprocess

PINS = [
    ('StarPilotHQ/StarPilot', 'refs/heads/testing', 'fe2b7d289c14d2c12674b3ad40e96f9506caea0e'),
    ('commaai/openpilot', 'refs/tags/v1.0', '8773a6b3f7a92479638e2e97829a10d067f61e27'),
    ('commaai/openpilot', 'refs/heads/master', '1b90e806774cb4e1e00b6621da6e5e890a5c3748'),
]


def check():
    changed = False
    for repo, ref, expected in PINS:
        result = subprocess.check_output(
            ['git', 'ls-remote', '--exit-code', 'https://github.com/'+repo+'.git', ref],
            text=True, timeout=30)
        actual, name = result.split()
        if name != ref:
            raise ValueError('Unexpected ref')
        changed |= actual != expected
        print(repo, ref, actual, 'unchanged' if actual == expected else 'review against '+expected)
    return int(changed)


if __name__ == '__main__':
    raise SystemExit(check())
