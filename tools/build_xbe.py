# -*- coding: utf-8 -*-
r"""2편 음성 자막 훅이 든 ma2.xbe 만들기 (12-17, 1편 build_xbe 바탕) — docs §5~6

  훅 두 곳
  · XACT 스트리밍 읽기 0xBE620 입구(게임이 XACT 의 ReadFile 칸 0x3E8694 에 끼운 함수, 53 56 8B 74 24 18):
    [esp+4] 핸들 · [esp+0x14] OVERLAPPED(+8 = 파일 안 위치). 위치가 음성 n번 «시작»과 같으면 지금 자막 = n번, 시작 시각 = KeTickCount.
    음악·효과음 스트림과 시작 위치가 겹치는 2곳은 «음성 핸들»(겹치지 않는 음성으로 처음 읽힐 때 기억)과 같을 때만.
  · D3D Swap 앞 0x42836 «xor eax,eax / call 0x40EE70»(게임이 Swap 을 부르는 유일한 자리) → 자막 그리고 원래 Swap.
  · 일시정지: byte [0x4D382A] ≠ 0 동안 시계 멈춤(T0 를 미룸) — 게임이 이 값으로 XACT 전체 일시정지(0xBC1B0)
  · 그리기 = 0xC0F40(eax=x, ecx=y, edx=UTF-16 글, 스택=글자 꾸밈 구조 0x40 B, cdecl) · 꾸밈 구조 = 0xC2470 초기화 +
    0xC2500(esi=글꼴, edi=구조) · 글꼴 = 0x2B46B0(edi=자원 관리자 [0x161B4B()+0x30], eax=경로, push 0, push &결과; ret 8) «\Interface\Fonts\ArialReg20.mgfont»(0x4765AC)
    · 검은 그림자(+2,+2) 먼저, 흰 글자 다음. 줄 x 는 빌드 때 글꼴 전진폭으로 가운데 정렬해 넣음.
  · 새 구역 .krsub: XON_RD 와 .data1 을 합쳐 빈 구역 칸 하나(1편 수법) · 이름은 머리 끝(0x12FC) 뒤

  입력 data/subs_<언어>.tsv: 음성번호(10진)<TAB>시작ms-끝ms:첫 줄/둘째 줄|…
  python tools/build_xbe.py [en|ko] → work/build/ma2.xbe
"""
import sys, os, struct, hashlib, re
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import punct, extract_voice
BASE = 0x10000; NEWVA = int(os.environ.get('KR_VA', '0x56A000'), 16)
READ, READ_RET = 0xBE620, 0xBE626
SWAP_AT, SWAP_FN, SWAP_RET = 0x42836, 0x40EE70, 0x4283D
DRAWSTR, STYLE_INIT, STYLE_SET, FINDRES, FONTPATH = 0xC0F40, 0xC2470, 0xC2500, 0x2B46B0, 0x4765AC
RESMGR = 0x161B4B        # ★0x2B46B0 은 EDI = [0x161B4B()+0x30](자원 관리자)를 받음 — 원래 호출 0x16106A~0x16107D 와 같게(12-17 1차 크래시 원인)
PAUSE, KTC = 0x4D382A, 0x4258E0
SCR_W = 640
Y2 = (404, 428)          # 두 줄 Y1·Y2 (480 기준, 아래 레이더·무기 칸 사이 가운데)
Y1 = 416                 # 한 줄 Y
P = lambda b, o: struct.unpack_from('<I', b, o)[0]


def voice_starts():
    """음성 번호 → 파일 안 시작 위치 · 겹치는(음악·효과음 스트림과 같은) 위치 집합"""
    d = open(os.path.join(ROOT, 'work', 'sound', 'Voice_English.xwb'), 'rb').read()
    S = {i: o for i, tag, ch, rate, o, s in extract_voice.entries(d)}
    coll = set(int(x) for x in open(os.path.join(ROOT, 'data', 'stream_collide.txt')).read().split())
    return S, coll


def widths():
    """빌드된 text.mgf 의 영어 ArialReg20 전진폭(한글 포함)"""
    import mgf
    p = os.path.join(ROOT, 'work', 'build', 'text.mgf')
    if not os.path.exists(p): p = os.path.join(ROOT, 'work', 'iso', 'text.mgf')
    m = mgf.Mgf(p); R = {q: i for i, q in m.paths.items()}
    t = m.data(R['interface/Fonts/English/ArialReg20.mgFont']).decode('latin-1'); A = {}
    for g in re.finditer(r'glyph\s*=\s*([^\r\n;]+)', t):
        f = [x.strip() for x in g.group(1).split(',')]; A[int(f[0], 16)] = int(f[5])
    return A


def load(lang):
    L = []
    for l in open(os.path.join(ROOT, 'data', 'subs_%s.tsv' % lang), encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        n, pg = l.rstrip('\n').split('\t')[:2]; pages = []
        for p in pg.split('|'):
            t, txt = p.split(':', 1); a, b = (int(x) for x in t.split('-'))
            txt = punct.strip(txt)     # ★전프로젝트 규칙: 문장부호 뒤 공백은 빌더에서 지움
            z = txt.split('/'); assert len(z) <= 2, l
            pages.append((a, b, z))
        L.append((int(n), pages))
    return L


def section(lang):
    ks = Ks(KS_ARCH_X86, KS_MODE_32); S, coll = voice_starts(); L = load(lang); A = widths()
    def W(s):
        miss = [c for c in s if ord(c) not in A]; assert not miss, ('글꼴에 없는 글자', s, miss)   # 인코딩 누락 = 빌드 에러
        return sum(A[ord(c)] for c in s)
    V = NEWVA
    CUR, T0, PREV, VH, FONT, FOK = V, V + 4, V + 8, V + 12, V + 16, V + 20
    STW, STB = V + 0x40, V + 0x80                    # 꾸밈 구조 흰·검 (0x40 B 씩)
    CODE = 0x600; TAB = V + CODE
    pool = bytearray(); tab = bytearray(); p0 = TAB + 12 * (len(L) + 1); seen = {}
    for n, pages in L:
        e = struct.pack('<HH', len(pages), 0)
        for a, b, z in pages:
            q1 = z[0].encode('utf-16-le') + b'\0\0'; q2 = (z[1].encode('utf-16-le') + b'\0\0') if len(z) > 1 else b''
            x1 = max(0, (SCR_W - W(z[0])) // 2); x2 = max(0, (SCR_W - W(z[1])) // 2) if len(z) > 1 else 0
            q = q1 + q2; q += b'\0' * (-len(q) % 4)
            e += struct.pack('<IIHHHH', a, b, len(q), len(q1) if q2 else 0, x1, x2) + q   # 시작ms·끝ms·글 길이·둘째 줄 자리·x1·x2·글
        if e not in seen: seen[e] = p0 + len(pool); pool += e
        tab += struct.pack('<III', S[n], 1 if S[n] in coll else 0, seen[e])
    tab += b'\0' * 12
    k_read = f"""
 pushal
 mov ecx, [esp+0x24]
 mov edx, [esp+0x34]
 test edx, edx
 jz R_no
 mov eax, [edx+8]
 test ebx, ebx
 jz R_no
 mov esi, [ebx+0x18]
 test esi, esi
 jz R_no
 cmp dword ptr [esi+0x30], 0x63696F56
 jne R_no
 cmp byte ptr [esi+0x34], 0x65
 jne R_no
 mov esi, {TAB}
R_find:
 mov ebx, [esi+8]
 test ebx, ebx
 jz R_no
 cmp eax, [esi]
 jne R_next
R_set:
 mov edi, [{KTC}]
 mov edi, [edi]
 mov [{T0}], edi
 mov [{PREV}], edi
 mov [{CUR}], ebx
 jmp R_no
R_next:
 add esi, 12
 jmp R_find
R_no:
 popal
 push ebx
 push esi
 mov esi, [esp+0x18]
 push {READ_RET}
 ret
"""
    k_swap = f"""
 pushal
 mov eax, {V + 0x300}
 call eax
 popal
 xor eax, eax
 mov ecx, {SWAP_FN}
 call ecx
 push {SWAP_RET}
 ret
"""
    k_draw = f"""
 mov esi, [{CUR}]
 test esi, esi
 jz D_ret
 cmp dword ptr [{FOK}], 0
 jne D_have
 mov eax, {RESMGR}
 call eax
 test eax, eax
 jz D_ret
 mov edi, [eax+0x30]
 test edi, edi
 jz D_ret
 push 0
 push {FONT}
 mov eax, {FONTPATH}
 mov ecx, {FINDRES}
 call ecx
 test al, al
 jz D_ret
 cmp dword ptr [{FONT}], 0
 je D_ret
 mov eax, {STW}
 mov ecx, {STYLE_INIT}
 call ecx
 mov eax, {STB}
 mov ecx, {STYLE_INIT}
 call ecx
 mov dword ptr [{STB}+4], 0
 mov dword ptr [{STB}+8], 0
 mov dword ptr [{STB}+12], 0
 push esi
 mov esi, [{FONT}]
 mov edi, {STW}
 mov eax, {STYLE_SET}
 call eax
 mov esi, [{FONT}]
 mov edi, {STB}
 mov eax, {STYLE_SET}
 call eax
 pop esi
 mov dword ptr [{FOK}], 1
D_have:
 mov eax, [{KTC}]
 mov eax, [eax]
 cmp byte ptr [{PAUSE}], 0
 je D_run
 mov ecx, eax
 sub ecx, [{PREV}]
 add [{T0}], ecx
D_run:
 mov [{PREV}], eax
 sub eax, [{T0}]
 movzx ecx, word ptr [esi]
 lea edi, [esi+4]
 xor ebx, ebx
D_page:
 test ecx, ecx
 jz D_done
 cmp [edi+4], ebx
 jbe D_max
 mov ebx, [edi+4]
D_max:
 cmp eax, [edi]
 jb D_skip
 cmp eax, [edi+4]
 jae D_skip
 push eax
 push ecx
 push ebx
 movzx edx, word ptr [edi+10]
 test edx, edx
 jz D_one
 lea edx, [edi+16]
 movzx eax, word ptr [edi+12]
 mov ecx, {Y2[0]}
 call D_line
 movzx edx, word ptr [edi+10]
 lea edx, [edi+edx+16]
 movzx eax, word ptr [edi+14]
 mov ecx, {Y2[1]}
 call D_line
 jmp D_drawn
D_one:
 lea edx, [edi+16]
 movzx eax, word ptr [edi+12]
 mov ecx, {Y1}
 call D_line
D_drawn:
 pop ebx
 pop ecx
 pop eax
D_skip:
 movzx edx, word ptr [edi+8]
 lea edi, [edi+edx+16]
 dec ecx
 jmp D_page
D_done:
 cmp eax, ebx
 jb D_ret
 mov dword ptr [{CUR}], 0
D_ret:
 ret
D_line:
 push eax
 push ecx
 push edx
 add eax, 2
 add ecx, 2
 push {STB}
 mov ebp, {DRAWSTR}
 call ebp
 add esp, 4
 mov edx, [esp]
 mov ecx, [esp+4]
 mov eax, [esp+8]
 push {STW}
 mov ebp, {DRAWSTR}
 call ebp
 add esp, 16
 ret
"""
    b = bytearray(CODE); R = []
    for a, s in ((0x100, k_read), (0x200, k_swap), (0x300, k_draw)):     # k_draw 는 0x300 고정(call 로 부름)
        c = bytes(ks.asm(s, V + a)[0]); assert c == bytes(ks.asm(s, V + a)[0]), '어셈블 결과가 매번 다름'
        assert a + len(c) <= {0x100: 0x200, 0x200: 0x300, 0x300: CODE}[a], ('코드 자리 넘침', hex(a))
        b[a:a + len(c)] = c; R.append(V + a)
    b += tab + pool; b += b'\0' * (-len(b) % 0x1000)
    print('자막', len(L), '개 · 글 묶음', len(pool), 'B · 구역', hex(len(b)))
    return bytes(b), R


def build(src, lang):
    b = bytearray(src); hp = P(b, 0x120) - BASE; n = P(b, 0x11C); E = {}
    for k in range(n):
        o = hp + 0x38 * k; nm = P(b, o + 0x14) - BASE; E.setdefault(bytes(b[nm:b.index(0, nm)]).decode(), o)

    def sec(o, fl, va, vs, raw):
        ra = len(b) + (-len(b) % 0x1000); b.extend(b'\0' * (ra - len(b))); b.extend(raw)
        struct.pack_into('<5I', b, o, fl, va, vs, ra, len(raw))
        b[o + 0x24:o + 0x38] = hashlib.sha1(struct.pack('<I', len(raw)) + raw).digest()
    x, y = E['XON_RD'], E['.data1']; xv, yv = P(b, x + 4), P(b, y + 4)
    assert xv + P(b, x + 8) <= yv and P(b, x) == 6 and P(b, y) == 7, (P(b, x), P(b, y))
    img = bytearray(yv + P(b, y + 8) - xv)
    img[:P(b, x + 16)] = b[P(b, x + 12):P(b, x + 12) + P(b, x + 16)]
    img[yv - xv:yv - xv + P(b, y + 16)] = b[P(b, y + 12):P(b, y + 12) + P(b, y + 16)]
    sec(x, 7, xv, len(img), bytes(img))
    assert NEWVA >= BASE + P(b, 0x10C)
    s, (k_read, k_swap, k_draw) = section(lang); sec(y, 7, NEWVA, len(s), s)
    hs = P(b, 0x108); assert hs == 0x12FC and not any(b[0x12FC:0x1310])
    b[0x1300:0x1307] = b'.krsub\0'; struct.pack_into('<IIII', b, y + 0x14, BASE + 0x1300, 0, BASE + 0x1308, BASE + 0x130A)
    struct.pack_into('<I', b, 0x108, 0x130C)
    struct.pack_into('<I', b, 0x10C, NEWVA + len(s) - BASE)
    t = E['.text']; f = P(b, t + 12) - P(b, t + 4)
    o = READ + f; assert b[o:o + 6] == bytes.fromhex('53568b742418')
    b[o:o + 6] = b'\xe9' + struct.pack('<i', k_read - READ - 5) + b'\x90'
    o = SWAP_AT + f; assert b[o:o + 7] == b'\x33\xc0\xe8' + struct.pack('<i', SWAP_FN - SWAP_AT - 7), b[o:o + 7].hex()
    b[o:o + 7] = b'\xe9' + struct.pack('<i', k_swap - SWAP_AT - 5) + b'\x90\x90'
    raw = bytes(b[P(b, t + 12):P(b, t + 12) + P(b, t + 16)]); b[t + 0x24:t + 0x38] = hashlib.sha1(struct.pack('<I', len(raw)) + raw).digest()
    return bytes(b)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    lang = sys.argv[1] if len(sys.argv) > 1 else 'en'
    out = build(open(os.path.join(ROOT, 'work', 'iso', 'ma2.xbe'), 'rb').read(), lang)
    os.makedirs(os.path.join(ROOT, 'work', 'build'), exist_ok=True)
    open(os.path.join(ROOT, 'work', 'build', os.environ.get('KR_OUT', 'ma2.xbe')), 'wb').write(out); print('실행 파일', hex(len(out)), hashlib.md5(out).hexdigest())
