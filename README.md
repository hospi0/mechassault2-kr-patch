# 멕어썰트 2: 론 울프 (MechAssault 2: Lone Wolf, Xbox World판) 한글 패치

MechAssault 2: Lone Wolf(Xbox)의 한글 패치입니다. 배포 묶음(xdelta)은 릴리즈에 있습니다. 이름·용어·말투는 [1편 한글 패치](https://github.com/hospi0/mechassault-kr-patch)와 맞췄습니다.

- 적용 대상: MechAssault 2 - Lone Wolf (World) (En,Ja,Fr,De,Es,It).iso
- 원본 md5: `81C139698300C13B361357ED3C16B66F`

## 방식

- 글: `text.mgf`(묶음 판 4) 안 영어 글(Persistent·Mission mgText)을 한글로 바꾸고, 글꼴 7종(mgFont)의 그림 장(8비트·엑스박스 스위즐)을 넓혀 한글 음절을 넣습니다. 1편과 같은 문장은 1편 번역을 그대로 씁니다.
- 음성 자막: 원래 자막이 없어서 실행 파일(`ma2.xbe`)에 훅을 넣었습니다. 게임이 XACT 의 스트리밍 읽기 함수 자리에 끼운 함수에서 «음성 묶음의 몇 번째 파형을 읽기 시작하는지»를 알아내고(묶음 이름으로 음성 묶음만), D3D Swap 직전에 경과 시간에 맞는 쪽을 게임 글꼴로 찍습니다. 일시 정지 깃발이 켜져 있으면 시계를 멈춥니다.
- 동영상: Bink 동영상 2편(NTSC·PAL)에 자막을 구워 다시 만들고, 소리 4트랙은 원래 순서·ID 대로 넣습니다.

## 폴더

- `data/` — 메뉴(`persistent_manual.tsv` → `persistent_kr.tsv`)·미션(`mission_kr.tsv`)·음성(`voice_kr.tsv` → `subs_ko.tsv`)·동영상(`movie_kr.tsv`)·용어(`glossary.md`)
- `tools/` — 묶음(`mgf.py`·`zmgf.py`)·글(`mgtext.py`·`mgtext2.py`)·글꼴(`mkfont.py`)·음성(`extract_voice.py`)·자막 배치(`layout.py`)·훅(`build_xbe.py`)·동영상(`movsub.py`)·디스크(`xiso.py`·`build_iso.py`)·배포(`make_dist.py`)
- `docs/` — 조사·작업 기록

빌드: `mk_persistent.py` → `build_text.py` → `layout.py ko` → `build_xbe.py ko` → (`movsub.py`) → `build_iso.py <원본> <출력>`

원본 게임 데이터(디스크·글·음성·영상)와 글꼴 파일은 들어 있지 않습니다. (1편 번역 사전 `work/dic_ma1.json` 은 1편 저장소의 번역에서 만듭니다.)
