"""Deterministic oracle; no model grader, network, or output repair."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'pitch-check/scripts'))
import score


def get_assert(output, context):
    issues = []
    try:
        data = json.loads(output) if isinstance(output, str) else output
        errors, warnings = score.validate(data)
        issues.extend(errors)
        issues.extend(warnings)  # Eval contract is stricter than the report's recovery behavior.
        if errors:
            return {'pass': False, 'score': 0, 'reason': '; '.join(issues)}
        variables = context['vars']
        expected = variables['expected']
        if data['pitch_id'] != variables['pitch_id']:
            issues.append('Wrong pitch_id')
        for key, value in expected.get('fields', {}).items():
            actual = data
            for part in key.split('.'):
                actual = actual[part]
            if actual != value:
                issues.append(f'{key}: expected {value!r}, got {actual!r}')
        for dimension, value in expected.get('scores', {}).items():
            actual = data['scores'][dimension]['score']
            allowed = value if isinstance(value, list) else [value]
            if actual not in allowed:
                issues.append(f'{dimension}: expected {allowed}, got {actual}')
        pitch = ' '.join(variables['pitch'].split())
        skipped = not data['is_stock_pitch'] or data['readability'] == 'unreadable'
        for dimension, result in data['scores'].items():
            level = result['score']
            if skipped:
                if level is not None or any(result[k] for k in ('short_reason', 'rationale', 'citations', 'missing_link')):
                    issues.append(f'{dimension}: skipped submission must have null score and empty content')
                continue
            if level == 0 and (result['citations'] or result['rationale'] != 'Missing: not in the pitch.'):
                issues.append(f'{dimension}: incorrect Missing contract')
            if level == 3 and result['missing_link']:
                issues.append(f'{dimension}: Complete must have empty missing_link')
            if level and not 4 <= len(result['short_reason'].split()) <= 10:
                issues.append(f'{dimension}: short_reason must be 4–10 words')
            for citation in result['citations']:
                excerpt = ' '.join(citation['excerpt'].split())
                if not excerpt or excerpt not in pitch:
                    issues.append(f'{dimension}: quote is not verbatim pitch text')
                if not citation['locator'].strip() or not citation['source'].strip():
                    issues.append(f'{dimension}: missing citation source/locator')
        for label in expected.get('unread_labels', []):
            if not any(label.casefold() in item.casefold() for item in data['exhibits_unread']):
                issues.append(f'Missing unread exhibit: {label}')
        if data['exhibits_unread'] and data['readability'] != 'partial':
            issues.append('Unread exhibits require partial readability')
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        issues.append(f'Invalid scorer output or expectation: {exc}')
    return {'pass': not issues, 'score': 0 if issues else 1,
            'reason': '; '.join(issues) if issues else 'Contract, citations, and case expectations passed'}
