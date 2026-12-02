#!/usr/bin/env python3
"""Fail the build when the daily trivia file breaks the year rules."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATH = ROOT / 'assets' / 'data' / 'trivia.json'
DATE_FMT = '%Y-%m-%d'


def check_trivia(path: Path) -> list[str]:
    errors: list[str] = []
    try:
        raw = path.read_text(encoding='utf-8')
    except OSError as exc:
        return [f'could not read {path}: {exc}']

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        return [f'{path}: invalid JSON ({exc})']

    if not isinstance(data, dict):
        return ['trivia file must be an object of date keys']

    seen: dict[str, dict[str, list[str]]] = {}
    question_count = 0

    for date_key in data:
        questions = data[date_key]
        try:
            datetime.strptime(date_key, DATE_FMT)
        except ValueError:
            errors.append(f'{date_key}: date key must be YYYY-MM-DD')
            continue

        if not isinstance(questions, list):
            errors.append(f'{date_key}: expected a list of 10 questions')
            continue

        if len(questions) != 10:
            errors.append(f'{date_key}: expected 10 questions, found {len(questions)}')

        year = date_key[:4]
        year_seen = seen.setdefault(year, {})

        for index, item in enumerate(questions, start=1):
            question_count += 1
            label = f'{date_key} question {index}'
            if not isinstance(item, dict):
                errors.append(f'{label}: question must be an object')
                continue

            text = item.get('question')
            options = item.get('options')
            answer = item.get('answer')
            explanation = item.get('explanation')

            if not isinstance(text, str) or not text.strip():
                errors.append(f'{label}: question text is missing')
                text = ''
            else:
                year_seen.setdefault(text, []).append(date_key)

            if not isinstance(options, list) or len(options) != 4 or not all(isinstance(option, str) and option.strip() for option in options):
                errors.append(f'{label}: expected 4 options')
            elif answer not in options:
                errors.append(f'{label}: answer is not one of the options')

            if not isinstance(explanation, str) or not explanation.strip():
                errors.append(f'{label}: explanation is missing')

    for year, questions in seen.items():
        for text, dates in questions.items():
            unique_dates = list(dict.fromkeys(dates))
            if len(dates) > 1:
                shown = ', '.join(unique_dates)
                errors.append(f'question repeats in {year}: "{text}" on {shown}')

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Check assets/data/trivia.json')
    parser.add_argument('--file', type=Path, default=DEFAULT_PATH, help='Trivia JSON file to check')
    args = parser.parse_args(argv)
    path = args.file
    errors = check_trivia(path)
    if errors:
        print('Trivia check failed:', file=sys.stderr)
        for error in errors:
            print(f'- {error}', file=sys.stderr)
        return 1

    data = json.loads(path.read_text(encoding='utf-8'))
    dates = len(data)
    questions = sum(len(items) for items in data.values())
    print(f'Trivia check passed: {dates} date(s), {questions} question(s), no repeats.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
