# IssueKing Studio | 이슈킹 스튜디오 v2.0

**쇼츠 기획 · 내레이션 · 자막 · 퀴즈 · 영상 렌더링을 하나의 흐름으로 연결하는 AI 활용 영상 제작 프로토타입.**

[실행 안내](docs/LOCAL_SETUP.md) · [검증 기록](docs/V2_TEST_RESULTS.txt) · [모바일 배포 계획](docs/MOBILE_DEPLOYMENT.md) · [v1 기록](docs/V1_README.md)

> 상태: 개발 브랜치 / 로컬 실행용 / [GitHub Actions 통합 테스트 통과](https://github.com/ygj0527-bit/ai-youtube-studio/actions/runs/53265573557). GitHub Pages만으로 자동 음성 서버를 동작시킬 수 없으며 외부 TTS 및 유료 서비스는 기본 비활성화되어 있습니다.

## 사용법 영상 · v2.0

[![이슈킹 스튜디오 v2.0 사용법 미리보기](docs/demo/IssueKing_v2_HowTo_poster.jpg)](docs/demo/IssueKing_v2_HowTo.mp4)

[47초 MP4 사용법 영상 열기](docs/demo/IssueKing_v2_HowTo.mp4) · [MP4 직접 다운로드](https://raw.githubusercontent.com/ygj0527-bit/ai-youtube-studio/feature/auto-narration-v2/docs/demo/IssueKing_v2_HowTo.mp4) · [영상 검증 기록](docs/demo/TUTORIAL_VERIFICATION.md)

실행 서버 시작 → 퀴즈 대본 → 쇼츠 설정 → 자동 내레이션/3초 대기 → 미리보기 → 영상·SRT·WAV 저장 → 재생 확인. 기존 v2 화면과 기능을 바탕으로 로컬에서 만든 한국어 자막형 **UI 재현 안내 영상**이며, 실제 브라우저 화면 녹화나 실제 한국어 여성 TTS 발음 시연은 아닙니다. 실제 기능의 Chromium 검증은 별도 [GitHub Actions 결과](https://github.com/ygj0527-bit/ai-youtube-studio/actions/runs/53265573557)를 확인하세요.

## 1. 문제와 개선 방향

기존 v1은 사용자 제공 음성 파일만 녹화에 연결했고 장면을 균등하게 나누었습니다. v2는 음성 생성 후 실제 샘플 길이로 장면 시간을 계산해 자막과 퀴즈 대기 구간을 맞춥니다.

| 기능 | v1 | v2 |
|---|---|---|
| 내레이션 | 파일 직접 첨부 | 로컬 한국어 여성 TTS / 직접 첨부 / 명시적 무음 |
| 장면 시간 | 균등 분할 | 자동 음성 모드에서 실제 PCM 샘플 기준 |
| 퀴즈 | 별도 대기 없음 | 명시적 [퀴즈] 표시, 0~15초 카운트다운 |
| 내보내기 | MediaRecorder | 오디오 포함 애니메이션 녹화 + FFmpeg 정지 장면 MP4 |
| 별도 파일 | 영상 | 영상, SRT, 내레이션 WAV |
| 실패 처리 | 음성 미첨부 시 무음 | 자동 음성 실패 시 영상 내보내기 차단 |
| 프로젝트 및 성과 | localStorage / CSV | 유지 |

## 2. 구성

```mermaid
flowchart LR
    A[주제·대본] --> B[장면 분리]
    B --> C[로컬 음성 엔진]
    C --> D[PCM WAV]
    B --> E[장면별 시간표]
    D --> E
    E --> F[Canvas 자막·퀴즈]
    D --> G[Web Audio 또는 FFmpeg]
    F --> G
    G --> H[영상 저장]
    E --> I[SRT]
```

- **Frontend**: HTML, JavaScript, Canvas, Web Audio, MediaRecorder, localStorage
- **Backend**: Python 표준 라이브러리 기반 로컬 전용 HTTP 서버, WAV, 선택 FFmpeg
- **TTS**: Windows SAPI / macOS Yuna(설치 필요), 사용자 지정 로컬 엔진, 승인 시에만 Azure 옵션
- **검증**: Node 테스트, Python 단위·HTTP API, FFmpeg 실제 H.264/AAC 인코딩, 브라우저 통합 테스트 코드

## 3. 실행

Python 3.10+ 설치 후 프로젝트 폴더에서:

```bash
python server.py
```

Windows는 `start_windows.bat`, macOS는 `start_macos.command`도 제공합니다. 브라우저에서 [http://127.0.0.1:8765/](http://127.0.0.1:8765/)를 엽니다.

한국어 여성 음성 설치가 필요합니다. Linux에서는 별도의 로컬 엔진을 구성해야 합니다. FFmpeg/ffprobe를 설치하면 빠른 MP4 저장을 사용할 수 있습니다.

대본 입력 예:

```text
[퀴즈] 공정능력을 나타내는 지표는 무엇일까요?
[정답] 대표적으로 Cp와 Cpk가 있습니다.
```

기본 대기 3초, 말하기 속도 0.90배. 명시적으로 `[퀴즈]`를 붙인 장면에만 대기 시간을 삽입합니다. 음성 합성 실패는 에러로 표시합니다.

## 4. 검증

```bash
node --test tests/*.mjs tests/*.cjs
python -m unittest discover -s tests -p 'test_server.py' -v
python tests/test_mp4.py  # FFmpeg, ffprobe 필요
```

브라우저 통합 테스트:

```bash
python -m pip install playwright
python -m playwright install chromium
python tests/test_browser.py
```

2027-01-02 기준 검증: Node 12/12(기존 smoke 3개 갱신 포함), Python 14/14, 실제 FFmpeg MP4 인코딩 1건, 실제 Chromium 통합 테스트 1건 모두 통과. 로컬 환경 검증에 이어 [GitHub Actions run #1](https://github.com/ygj0527-bit/ai-youtube-studio/actions/runs/53265573557)에서 전체 테스트를 성공했습니다. MP4는 5초 H.264/AAC를 확인하고 3초 대기 중 중앙 구간이 무음인지 측정했습니다. 실제 Chromium은 대본 생성·SRT 다운로드·정지 장면 MP4 및 애니메이션 영상의 오디오 트랙과 비무음 신호·첨부 음성 누락 차단을 확인했습니다.

**검증 한계:** 실제 Chromium 및 FFmpeg 테스트에서 한국어 발화 대신 테스트 신호음을 사용했습니다. 실제 한국어 여성 음성의 발음·자연스러움, Windows/macOS TTS 합성, iPhone Safari, Azure 서비스 및 YouTube 업로드는 미검증입니다. 실행 결과 및 로그는 [검증 기록](docs/V2_TEST_RESULTS.txt)을 확인하세요.

## 5. 범위와 안전성

- 기본 서버는 loopback(127.0.0.1)에 바인딩되며 공개 서비스용이 아닙니다.
- Azure는 명시적 옵션과 별도 계정 설정이 있어야만 사용됩니다. 유료 서비스 사용·키 발급·실제 API 호출을 수행하지 않았습니다.
- 실제 YouTube 자동 업로드·조회수 성과 또는 수익 실적을 주장하지 않습니다.
- iPhone 단독 이용은 별도 모바일 백엔드 배포가 필요합니다. [배포 계획](docs/MOBILE_DEPLOYMENT.md)을 참고하세요.
- 프로젝트 역할: 요구사항·UI 기획, AI 활용 구현, 테스트 중심 검증. 기존 main v1을 보존한 개발 브랜치에서 개선합니다.
