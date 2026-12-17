# -*- coding: utf-8 -*-
r"""한글 text.mgf 만들기 (2편, 12-17 — 1편 build_text 바탕)
  · 글꼴: interface/Fonts/English/ 7종(DigitalReadout 숫자 전용 제외) 한 장 그림을 넓혀 한글(번역 파일 전부의 음절 + …)
    크기 = 높이 × 0.78 · Eurostile(가는 글꼴)만 맑은 고딕 보통, 나머지 굵게 · 칸 배치·부호 여백은 mkfont(1편 고친 판)
  · 글: data/persistent_kr.tsv·mission_kr.tsv·credits_kr.tsv (번호 16진<TAB>한글, «\n» = 줄바꿈) → interface/Text/English/*.mgText
  python tools/build_text.py → work/build/text.mgf + work/check/font_*.png"""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import mgf, mkfont, mgtext, fontprev, punct
BOLD, REG = r'C:\Windows\Fonts\malgunbd.ttf', r'C:\Windows\Fonts\malgun.ttf'
FONTS = [('ArialReg20', BOLD), ('ArialUnicodeMSBold10', BOLD), ('ArialUnicodeMSBold14', BOLD), ('EigenstateReg16', BOLD),
         ('EurostileXboxThin16', REG), ('ImpactReg18', BOLD), ('LucidaConsoleBold14', BOLD)]
TEXTS = [('Persistent', 'persistent_kr.tsv'), ('Mission', 'mission_kr.tsv'), ('Credits', 'credits_kr.tsv')]
FD, TD = 'interface/Fonts/English/', 'interface/Text/English/'


TOK = re.compile(r'%[-0-9.]*[a-zA-Z]|<[^>]{1,20}>')


def en_lines(name):
    import mgtext2
    m = mgf.Mgf(os.path.join(ROOT, 'work', 'iso', 'text.mgf')); R = {p: i for i, p in m.paths.items()}
    return dict(mgtext2.load_bytes(m.data(R[TD + name + '.mgText'])))


def tr(f):
    out = {}; p = os.path.join(ROOT, 'data', f)
    if not os.path.exists(p): return out
    for l in open(p, encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        n, t = l.rstrip('\n').split('\t', 1); t = t.replace('\\n', '\n')
        out[int(n, 16)] = punct.strip(t)
    return out


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    src = os.path.join(ROOT, 'work', 'iso', 'text.mgf'); m = mgf.Mgf(src); R = {p: i for i, p in m.paths.items()}
    T = {name: tr(f) for name, f in TEXTS}
    bad = []                                                             # ★원문 토큰(%s·%0H·<PLAYERNAME> 등)은 번역에서도 같은 묶음
    for name, f in TEXTS:
        E = en_lines(name)
        for n, k in T[name].items():
            assert n in E, (name, hex(n), '원문에 없는 번호')
            if sorted(TOK.findall(E[n])) != sorted(TOK.findall(k)): bad.append((name, '%05X' % n, E[n], k))
    assert not bad, ('토큰 다름', bad[:10], len(bad))
    voice = [l.rstrip('\n').split('\t')[2] for l in open(os.path.join(ROOT, 'data', 'voice_kr.tsv'), encoding='utf-8') if not l.startswith('#') and l.strip()]
    chars = ''.join(t for d in T.values() for t in d.values()) + ''.join(punct.strip(v) for v in voice) + '…'   # 음성 자막(ArialReg20)도
    bad = sorted(set(c for c in chars if ord(c) > 0xFF and not (0xAC00 <= ord(c) <= 0xD7A3) and c not in '…'))
    assert not bad, ('글꼴에 넣을 수 없는 글자', bad)                      # 인코딩 누락 = 빌드 에러
    repl = {}
    for name, ttf in FONTS:
        mf = m.data(R[FD + name + '.mgFont'])
        mats = re.findall(r'material\s*=\s*"([^"]+)"', mf.decode('latin-1')); tifs = {k: m.data(R[FD + p.split('/')[-1]]) for k, p in enumerate(mats)}
        H = int(re.search(r'Height\s*=\s*(\d+)', mf.decode('latin-1')).group(1)); size = round(H * 0.78)
        nf, nt, prev, n = mkfont.build(mf, tifs, chars, size, ttf=ttf)
        repl[FD + name + '.mgFont'] = nf
        for k, b in nt.items(): repl[FD + mats[k].split('/')[-1]] = b
        TT = dict(tifs); TT.update(nt); fontprev.line(nf, TT, '게임 계속 미션 다시 시작, 오른쪽 트리거를 당겨 레이저를 쏘세요.', 2).save(os.path.join(ROOT, 'work', 'check', 'font_%s.png' % name))
        print('%-22s 크기 %2d 새 글자 %4d 장 %s' % (name, size, n, mkfont.parse_tif(list(nt.values())[0])[:2]))
    for name, f in TEXTS:
        if not T[name]: continue
        p = TD + name + '.mgText'
        repl[p] = mgtext.write(m.data(R[p]), T[name]); print(name, '번역', len(T[name]), '줄')
    out = mgf.rebuild(src, repl)
    os.makedirs(os.path.join(ROOT, 'work', 'build'), exist_ok=True)
    open(os.path.join(ROOT, 'work', 'build', 'text.mgf'), 'wb').write(out); print('text.mgf', len(out))
