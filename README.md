# IssueKing Studio | 이슈킹 스튜디오

**쇼츠 기획에서 장면 구성, 브라우저 렌더링, 콘텐츠 성과 분석까지 이어지는 AI 활용 영상 제작 워크플로 프로토타입.**

[실행용 HTML](IssueKing_Studio.html) · [자동 테스트](tests/smoke.test.mjs)

![JavaScript](https://img.shields.io/badge/JavaScript-ES2020+-F7DF1E?logo=javascript&logoColor=black) ![Canvas](https://img.shields.io/badge/Web_API-Canvas%20%2F%20MediaRecorder-0069B4) ![Node test](https://img.shields.io/badge/Local_tests-3%2F3_passed-238636)

## 1. 문제와 해결 방향

짧은 영상을 제작할 때 주제 선정·대본 분리·미리보기·내보내기·실적 정리가 여러 도구에 흩어져 있다. 이 프로젝트는 반복 제작 작업을 하나의 브라우저 워크플로로 모으는 것을 목표로 한다.

## 2. 구현 범위

| 제작 단계 | 확인된 구현 |
|---|---|
| 기획 | 주제와 대본 입력, 규칙 기반 장면 생성 |
| 구성 | 길이·화면비·스타일 설정, 길이 초과 입력 제한 |
| 미리보기 | Canvas 프레임 렌더링 및 장면 탐색 |
| 내보내기 | Canvas 스트림과 MediaRecorder, 사용자 제공 오디오 결합 |
| 프로젝트 보관 | localStorage 기반 프로젝트 저장 |
| 성과 분석 | YouTube Studio CSV 조회수·구독자수 집계 및 순위 화면 |

```mermaid
flowchart LR
  A[주제 / 대본] --> B[장면 분리]
  B --> C[Canvas 미리보기]
  C --> D[MediaRecorder]
  E[선택: 사용자 오디오] --> D
  D --> F[영상 파일]
  G[실적 CSV] --> H[집계 / 순위]
```

**기술:** HTML/CSS, JavaScript, Canvas API, MediaRecorder, Web Audio API, localStorage, CSV 파싱.

이 저장소는 독립 HTML 프로토타입이다. 장면 생성은 규칙 기반이며 외부 LLM 호출이나 실제 YouTube 자동 업로드를 내장한 완성형 서비스가 아니다. 브라우저가 제공하는 코덱에 따라 영상 형식이 달라질 수 있다. 접근 제한된 운영 스튜디오 및 개인 채널 인증 정보는 포함하지 않는다.

## 3. 실행 방법

```bash
python -m http.server 8000
```
브라우저에서 `http://localhost:8000/IssueKing_Studio.html`을 열고 주제와 대본을 입력한다. 장면 구성 후 미리보기와 내보내기를 실행한다. 최신 Chrome 계열 브라우저를 권장한다.

## 4. 검증

```bash
node --test tests/*.mjs
```

**2026-12-31, Node.js 24.24.0: 3/3 테스트 통과.** HTML 구조, JavaScript 문법, 장면 생성 및 길이 초과 거부 로직을 검증했다. 실제 브라우저별 영상 인코딩·업로드·수익화는 이번 자동 테스트에 포함하지 않았다.

## 5. 개선 방향

- 영상 내보내기 종단간 테스트 및 코덱 호환성 측정
- 승인된 AI 모델 API 연동과 대본 품질 평가
- YouTube OAuth 및 업로드 검증, 저작권·사용 권한 확인 흐름
- 제작 소요시간, 완주율 등 지표를 수집하여 워크플로 개선

**프로젝트 역할:** 콘텐츠 제작 요구사항 및 UI 기획, AI 활용 구현·반복 개선, 코드 기반 검증. 영상 수익이나 생산성 향상률을 측정한 실적은 주장하지 않는다.
