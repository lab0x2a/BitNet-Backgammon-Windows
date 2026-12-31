"""Fail the release gate on missing reports, failed scans or severe results."""
import json
import sys
from pathlib import Path


def check(folder):
    runs = blocked = 0
    for report in Path(folder).rglob('*.sarif'):
        for run in json.loads(report.read_text(encoding='utf-8-sig'))['runs']:
            if any(i.get('executionSuccessful') is False for i in run.get('invocations', [])):
                raise ValueError('CodeQL reported an unsuccessful scan')
            tool = run['tool']
            components = [tool['driver'], *tool.get('extensions', [])]
            rules = {r['id']: r for c in components for r in c.get('rules', [])}
            runs += 1
            for result in run['results']:
                rule = rules[result['ruleId']]
                severity = rule.get('properties', {}).get('security-severity')
                level = result.get('level', rule.get('defaultConfiguration', {}).get('level'))
                if level == 'error' or (severity is not None and float(severity) >= 7):
                    blocked += 1
    if not runs:
        raise ValueError('Missing CodeQL results')
    if blocked:
        raise ValueError(f'{blocked} blocking results. Review GitHub code scanning alerts.')
    print(f'Checked {runs} CodeQL runs.')


if __name__ == '__main__':
    check(sys.argv[1])
