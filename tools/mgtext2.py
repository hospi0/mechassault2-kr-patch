# -*- coding: utf-8 -*-
r"""2편 mgText 읽기 (12-17): 앞 4 B(00 00 01 00) + MGIc·TEXT·«ver »·«data» 덩어리. data +8: 크기·개수·첫 번호·끝 번호·0x10 · (번호, 위치)×개수 · 문자열 = data+8+위치 UTF-16
  python tools/mgtext2.py <파일|mgf경로> [찾을 글]"""
import struct, sys


def load_bytes(d):
    p = d.find(b'data'); size, cnt = struct.unpack_from('<2I', d, p + 4); base = p + 8; out = []
    for i in range(cnt):
        n, o = struct.unpack_from('<2I', d, p + 0x18 + 8 * i); s = base + o; e = s
        while d[e:e + 2] != b'\0\0': e += 2
        out.append((n, d[s:e].decode('utf-16-le')))
    return out


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    for n, t in load_bytes(open(sys.argv[1], 'rb').read()):
        if len(sys.argv) < 3 or sys.argv[2].lower() in t.lower(): print('%05X\t%s' % (n, t.replace('\n', '\\n')))
