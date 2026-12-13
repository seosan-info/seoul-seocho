#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""인라인 JS·data-clinic.js esprima 문법 검사."""
import re, sys, esprima, json
ROOT = '/workspace/work/seoul-seocho'
html = open(f'{ROOT}/index.html', encoding='utf-8').read()
blocks = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', html, re.S)
bad = 0
for i, b in enumerate(blocks):
    try:
        esprima.parseScript(b)
    except Exception as e:
        bad += 1
        print(f'inline#{i} ERROR: {e}')
for f in ('data-clinic.js', 'sw.js'):
    try:
        esprima.parseScript(open(f'{ROOT}/{f}', encoding='utf-8').read())
    except Exception as e:
        bad += 1
        print(f'{f} ERROR: {e}')
print('blocks', len(blocks), 'errors', bad)
sys.exit(1 if bad else 0)
