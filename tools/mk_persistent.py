# -*- coding: utf-8 -*-
r"""data/persistent_kr.tsv 만들기 (2편 12-17) — 1편 번역 사전(work/dic_ma1.json: 1편 영어 원문 → 1편 한글, 하스피 «1편하고 통일») + data/persistent_manual.tsv(손 번역이 이김)
  python tools/mk_persistent.py"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIC = json.load(open(os.path.join(ROOT, 'work', 'dic_ma1.json'), encoding='utf-8'))
E = [l.rstrip('\n').split('\t', 1) for l in open(os.path.join(ROOT, 'work', 'text', 'en_Persistent.tsv'), encoding='utf-8')]
M = {}
for l in open(os.path.join(ROOT, 'data', 'persistent_manual.tsv'), encoding='utf-8'):
    if l.startswith('#') or not l.strip(): continue
    n, t = l.rstrip('\n').split('\t', 1); M[n] = t
out = ['# Persistent.mgText 번호(16진)\t한글 — tools/mk_persistent.py 가 만듦(1편 사전 + data/persistent_manual.tsv). 고칠 땐 manual 을 고칠 것']
for n, t in E:
    if n in M: out.append(n + '\t' + M[n])
    elif t.strip() and t.strip() in DIC: out.append(n + '\t' + DIC[t.strip()])
open(os.path.join(ROOT, 'data', 'persistent_kr.tsv'), 'w', encoding='utf-8').write('\n'.join(out) + '\n'); print('Persistent', len(out) - 1, '줄')
