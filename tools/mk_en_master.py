# -*- coding: utf-8 -*-
r"""음성 받아쓰기 → 구간 원문표 (2편 12-17): work/asr.json → work/en_master.tsv (음성번호<TAB>구간<TAB>시작ms<TAB>끝ms<TAB>영어)
  + 큐 이름(work/cues.tsv 있으면 붙임은 나중) · python tools/mk_en_master.py"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(ROOT, 'work', 'asr.json'), encoding='utf-8')); o = []
for k in sorted(R, key=int):
    i = 0
    for a, b, t, lp, ns in R[k]['seg']:
        t = t.strip()
        if not t: continue
        o.append('%s\t%d\t%d\t%d\t%s' % (k, i, round(a * 1000), round(b * 1000), t)); i += 1
open(os.path.join(ROOT, 'work', 'en_master.tsv'), 'w', encoding='utf-8').write('\n'.join(o) + '\n'); print('구간', len(o))
