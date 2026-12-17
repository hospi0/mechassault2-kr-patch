# -*- coding: utf-8 -*-
r"""2편 음성 꺼내기 (12-17) — Audio\Voice_English.DVDxwb(XACT WBND 판 3)
  머리 +8: 구역 4개(위치, 크기) = 묶음 정보·항목표(24 B)·?·음성 자료 · 항목 = 깃발·형식·위치·길이·고리 2개
  형식: 하위 2비트 1 = Xbox ADPCM(블록 36 B/채널, 64 샘플) · 채널 3비트 · 표본율 26비트
  → work/voice/<번호 3자리>.wav(원래 22 kHz) + work/voice16/(받아쓰기용 16 kHz). 이름은 xsb 큐 표로 나중에 붙임
  python tools/extract_voice.py"""
import os, struct, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FF = r'C:\claude\utils\ffmpeg-9.0.1-essentials_build\bin\ffmpeg.exe'


def entries(d):
    seg = [struct.unpack_from('<2I', d, 8 + 8 * i) for i in range(4)]
    n = struct.unpack_from('<I', d, seg[0][0] + 4)[0]; wo = seg[3][0]
    for i in range(n):
        fl, fm, o, s, lo, ll = struct.unpack_from('<6I', d, seg[1][0] + 24 * i)
        yield i, fm & 3, (fm >> 2) & 7, (fm >> 5) & 0x3FFFFFF, wo + o, s


def riff(ch, rate, data):
    ba = 36 * ch; fmt = struct.pack('<HHIIHHHH', 0x69, ch, rate, rate * ba // 64, ba, 4, 2, 64)
    return b'RIFF' + struct.pack('<I', 4 + 8 + len(fmt) + 8 + len(data)) + b'WAVE' + b'fmt ' + struct.pack('<I', len(fmt)) + fmt + b'data' + struct.pack('<I', len(data)) + data


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'sound', 'Voice_English.xwb'), 'rb').read()
    for k in ('voice', 'voice16'): os.makedirs(os.path.join(ROOT, 'work', k), exist_ok=True)
    n = 0
    for i, tag, ch, rate, o, s in entries(d):
        assert tag == 1, (i, tag)
        raw = os.path.join(ROOT, 'work', '_%03d.raw.wav' % i); open(raw, 'wb').write(riff(ch, rate, d[o:o + s]))
        subprocess.run([FF, '-v', 'error', '-y', '-i', raw, os.path.join(ROOT, 'work', 'voice', '%03d.wav' % i)], check=True)
        subprocess.run([FF, '-v', 'error', '-y', '-i', raw, '-ar', '16000', '-ac', '1', os.path.join(ROOT, 'work', 'voice16', '%03d.wav' % i)], check=True)
        os.remove(raw); n += 1
    print('음성', n, '개')
