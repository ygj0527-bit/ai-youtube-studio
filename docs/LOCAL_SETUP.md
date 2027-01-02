# 이슈킹 스튜디오 v2.0 — 자동 내레이션 개선본
기준: 2027-01-02 / GitHub 원본 HTML blob `e301363978fb271ed0bb247313e0d5ff9cd91e95`.
**기존 main 브랜치의 v1을 보존하고, 이 개선본은 별도 개발 브랜치에 저장합니다.** 클론 또는 ZIP 다운로드 후 실행하세요.

## 1. 실행 (기본 무료·로컬)
- Windows 10/11: Python 3.10 이상 설치 후 `start_windows.bat` 더블 클릭. Windows 설정 > 시간 및 언어 > 언어 및 지역에서 한국어 음성 기능을 설치하세요. System.Speech에서 접근 가능한 한국어 여성 SAPI 음성이 있어야 합니다(예: Heami). Narrator에서만 보이는 최신 음성과 SAPI 음성은 다를 수 있습니다.
- macOS: Python 3.10 이상, 손쉬운 사용 > 읽기 및 말하기(또는 말하기 콘텐츠)에서 한국어 Yuna 음성을 다운로드합니다. 터미널에서 이 폴더로 이동하고 `python3 server.py` 실행. 또는 `start_macos.command` 실행. `say -v '?'` 목록의 실제 이름이 다르면 `IK_MAC_VOICE`로 지정.
- 브라우저가 열리지 않으면 Chrome/Edge에서 **http://127.0.0.1:8765/** 로 접속.
- 서버를 끌 때는 터미널에서 Ctrl+C. 포트가 충돌하면 `python server.py --port 8766`으로 바꿉니다.
- 자동 모드에서는 HTML만 더블 클릭하거나 GitHub Pages에서 여는 방식으로는 TTS가 작동하지 않습니다. 실행용 서버가 필요합니다.
- Python 서버는 127.0.0.1에만 연결되며 외부/공개 배포용이 아닙니다. iPhone 단독 실행, 여러 사용자 공동 사용, 공개 웹 배포는 별도 호스팅 설계가 필요합니다.

## 2. 영상 만드는 방법
1. 영상 주제와 대본, 화면 비율, 영상 스타일, 목표 길이를 설정합니다. 기존의 기본 질문형 대본도 유지됩니다.
2. 내레이션: 자동(한국어 여성) / 직접 첨부 / 의도적 무음. 기본은 자동, 말하기 속도 0.90배.
3. 퀴즈 대기시간(0~15초, 기본 3초)을 선택합니다. 예:
   ```
   [퀴즈] 공정능력을 나타내는 지표는 무엇일까요?
   [정답] 대표적으로 Cp와 Cpk가 있습니다.
   다음 퀴즈도 함께 풀어 보세요.
   ```
   일반 물음표 문장은 자동으로 퀴즈로 표시하지 않습니다. 명시적으로 [퀴즈]를 붙인 장면만 기다립니다. 표시 기호는 음성/자막에서 제외합니다.
4. **영상 자동 생성**을 누르면 문장별 WAV를 만들고 실제 PCM 샘플 수로 장면 시간을 계산합니다. 음성 끝에서 대기시간을 시작하고 답이 다음 장면이면 답 직전에 카운트다운이 끝납니다.
5. 재생/장면 탐색으로 확인합니다. 목표 시간보다 내레이션+대기가 길면 실제 길이를 표시하며 자동 연장합니다(180초 상한). 짧으면 일반 장면에 남는 시간을 분배합니다. 자막은 문장/장면 단위이며 단어 단위 정렬은 아닙니다.
6. **영상 내보내기**: 기존 애니메이션 캔버스를 브라우저 MediaRecorder로 실시간 녹화하며 Web Audio로 오디오 트랙을 연결합니다. 지원되는 WebM/MP4 형식을 선택합니다. 생성 실패 시 무음 저장으로 넘어가지 않습니다. 탭을 열어 둡니다.
7. **빠른 MP4 저장 · 정지 장면**: FFmpeg/ffprobe가 PATH에 있으면 캔버스 장면 이미지 + 퀴즈 카운트다운 + 생성 WAV를 H.264/AAC MP4로 변환합니다. 정지 장면이므로 기존 움직이는 배경 애니메이션은 생략됩니다. 자동 모드 전용. FFmpeg 설치는 공식 https://ffmpeg.org/download.html 참고.
8. 접힌 '장면 대본 · 내레이션 파일 · 업로드 정보'에서 SRT 및 내레이션 WAV를 따로 다운로드할 수 있습니다.
9. 기존 프로젝트 저장/열기, 일정 및 CSV 분석 메뉴는 유지합니다. 음성 자체는 프로젝트에 저장되지 않아 다시 생성해야 합니다. 직접 첨부 모드의 자막은 예상 시간표 기준이며 첨부 음성 자동 강제 정렬은 하지 않습니다.

## 3. 엔진 및 비용 비교
| 방식 | 비용/조건 | 결과 저장/주의점 |
|---|---|---|
| Windows SAPI / macOS Yuna | OS 내장 음성, 추가 API 비용 없음 | 실제 로컬 WAV, 네트워크 불필요(음성팩 처음 설치 제외). 품질은 OS/음성별 차이. 수익화 전 해당 음성 사용조건 확인 |
| 브라우저 speechSynthesis | 직접 청취 무료 | 웹 API 자체가 저장 가능한 PCM이나 MediaStream을 반환하지 않으므로 영상 파일 오디오용으로 채택하지 않음 |
| 자체 설치 로컬 음성 엔진 | 모델·하드웨어에 따라 무료 또는 저비용 | `custom` 래퍼 지원. 한국어 여성 음성 모델은 포함하지 않음. 모델의 상업 사용 라이선스 확인 |
| Azure AI Speech F0/S0 | 공식 F0 Standard Neural 월 50만 문자 무료 표기; 유료 가격은 지역·SKU별 확인 | SunHiNeural 한국어 여성; 공식 REST WAV. 대본은 Microsoft로 전송. **기본 비활성화이며 실제 호출하지 않았음** |
| 비공식 edge-tts | 별도 API 키 없이 온라인 서비스 이용 가능 | 서비스 지속성 및 상업적 사용 조건 불명확, 수익화용 기본 엔진에서는 제외 |

예: 영상당 500자 × 월 100편 = 50,000자(단순 입력 글자 수, 실제 청구 단위와 재생성 포함량은 제공사 기준). F0 한도 50만 문자 내일 가능성이 높으나 계정·리전 조건 및 음성 과금 단위를 확인해야 합니다.
참고: Microsoft [공식 가격](https://azure.microsoft.com/en-us/pricing/details/speech/), [지원 음성](https://learn.microsoft.com/ko-kr/azure/ai-services/speech-service/language-support), [REST API](https://learn.microsoft.com/ko-kr/azure/ai-services/speech-service/rest-text-to-speech), [Windows 음성](https://support.microsoft.com/en-us/accessibility/windows/narrator/appendix-a-supported-languages-and-voices), [macOS 음성](https://support.apple.com/guide/mac-help/mchlp2290/mac), [Web Speech API](https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesis/speak), [edge-tts](https://github.com/rany2/edge-tts).

### Azure 선택지는 승인 후에만 사용
코드에는 공식 REST 통합만 포함되어 있고, 유료 서비스 가입/결제/API 호출·키 발급은 수행하지 않았습니다. 승인 및 F0 또는 허용 요금제 확인 후 환경 변수 `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`을 로컬 터미널에 지정하고 `python server.py --engine azure --allow-azure`로 실행할 수 있습니다. 기본 실행에는 이 옵션이 없어 호출되지 않습니다. 키는 GitHub/HTML에 넣거나 공유하지 마세요. F0인지 확인하는 절차는 사용자 계정의 Azure Portal이 필요하며 코드가 F0 여부를 자동으로 검증하지는 않습니다. S0 키를 제공하면 과금될 수 있습니다.

### 로컬 사용자 지정 엔진 (Linux 포함)
환경변수 `IK_LOCAL_TTS`에 신뢰할 수 있는 실행파일 경로를 지정하고 `python3 server.py --engine custom` 실행. 래퍼는 세 인수 (UTF-8 텍스트 입력경로, WAV 출력경로, 속도 배수)를 받아 24kHz mono PCM16 WAV를 생성해야 합니다. 로컬 모델은 별도 설치 및 한국어 여성 발음·상업 사용 조건 확인 필요. 임의 모델 다운로드나 실행은 하지 않았습니다.

## 4. 테스트
Python 기본 패키지만 사용. Node.js는 JS 테스트에만 필요.
```sh
python -m unittest discover -s tests -p 'test_server.py' -v
node --test tests/test_core.cjs tests/test_ui_mock.cjs
python tests/test_mp4.py   # FFmpeg/ffprobe 설치 필요
```
브라우저 실물 테스트(무료 개발 도구; 별도 설치):
```sh
python -m pip install playwright
python -m playwright install chromium
python tests/test_browser.py
```
테스트용 웹 열기: `python server.py --test-fixture` (실제 음성 대신 구별되는 440Hz 테스트 신호). 실제 영상에 사용하지 마세요.

## 5. 현재 검증 범위
- JS 단위 테스트 8/8, JS UI 연결 모의 테스트 1/1, 갱신한 smoke 테스트 3/3, Python 단위/API 14/14 통과. 모의 테스트는 오디오 트랙 연결 및 무음 실패 차단을 확인하며 브라우저 자체 녹화 검증은 아닙니다.
- 실제 FFmpeg 빠른 MP4 API 테스트 통과: 5.0초 H.264 영상 + AAC 오디오, 퀴즈 대기 3.0초. 테스트 신호 구간 최대 PCM 절대값 1810, 대기 구간 중앙의 최대 절대값 0.
- Python 컴파일 및 인라인 JS/핵심 JS 구문 검사 통과.
- 실제 Chromium 통합 테스트는 [GitHub Actions](https://github.com/ygj0527-bit/ai-youtube-studio/actions/runs/53265573557)에서 통과했습니다. 테스트 신호음 사용: UI 생성, SRT, 빠른 MP4, 움직이는 영상 출력에 비무음 오디오 포함, 첨부 누락 시 차단 확인. 실제 Windows/macOS 한국어 여성 합성, 자연스러움·발음 청취, Azure 호출, iPhone Safari 및 화면의 시각 품질은 미검증입니다.
- 빠른 MP4 검증은 테스트 생성 JPEG와 신호음으로 서버 경로를 검증한 것이며 실제 UI 캔버스 캡처와 사람 목소리 출력의 검증은 아닙니다.
- 본 패키지는 로컬용 프로토타입입니다. Python HTTP 서버는 공개 배포에 적합하지 않습니다. 서버 인증/접근 제한·요금 한도·개인정보·호스팅을 별도로 검토해야 합니다.

## 6. 배포 범위
기본 엔진은 로컬 유지, Azure 비활성. GitHub Pages는 정적 호스팅이므로 자동 TTS 서버를 실행할 수 없습니다. 서버 호스팅은 별도 검토와 승인 필요. [모바일 배포 검토](MOBILE_DEPLOYMENT.md)를 참고하세요. API 키, 사용자 음성, 테스트 결과 미디어는 저장소에 넣지 않습니다.
