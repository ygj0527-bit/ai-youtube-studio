# iPhone에서 실행하는 방법: 배포 검토 (미배포)

2027-01-02 기준. 유료 서비스 및 계정 설정/가입은 승인하지 않았으므로 실제 배포나 TTS 클라우드 호출은 진행하지 않습니다.

## 접근 방식

| 방법 | 비용 | iPhone 단독 | 제약 |
|---|---|---|---|
| 현재 PC 로컬 | OS 음성 자체에 추가 API 비용 없음 | 불가 | 로컬 Python 서버와 SAPI/Yuna 설치, PC 필요 |
| GitHub Pages | 공개 repo 정적 호스팅 무료 | 화면만 가능 | Python 음성·FFmpeg 서버를 실행하지 못함 |
| Render 무료 웹 서비스 + 공식 Azure Speech F0 후보 | 무료 한도 내에서만 가능 | 가능하도록 구성 가능 | 계정 필요, F0 확인 필요, 스핀다운, 자원/대역폭 제한, 인증·비용 통제 구현 필요 |
| 지속 운영용 웹 서버 | 유료 가능 | 가능 | 비용, 개인정보, 사용자 인증 및 모니터링 별도 승인 |

[GitHub Pages 공식 문서](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)는 정적 호스팅을 설명합니다. [Render 무료 플랜](https://render.com/docs/free)은 무료 인스턴스 월 750시간, 15분 비활동 후 중단 및 약 1분 재기동, 임시 파일시스템 등 제약을 명시합니다. 무료 플랜은 제품 운영보다는 테스트/개인 프로젝트용입니다. [Azure 공식 가격](https://azure.microsoft.com/en-us/pricing/details/speech/)에서 실제 리전과 F0 조건을 확인해야 합니다. F0 자격 및 과금 방지 여부는 계정 설정에서 검증해야 합니다.

## 권장 모바일 MVP (향후 구현)

```mermaid
flowchart LR
  A[iPhone Safari / HTTPS] --> B[인증된 웹 앱]
  B --> C[서버: Python API]
  C --> D[허용된 TTS]
  C --> E[FFmpeg MP4 인코딩]
  E --> A
```

1. 계정 및 월 한도 확인: **유료 플랜 전환 금지**, 외부 대본 전송 고지 및 별도 승인.
2. 운영용 Python 웹 프레임워크/WSGI 서버, 인증, 동일 출처 HTTPS, 비밀 환경 변수, 요청 제한과 동시성 제한 구현. 현재의 로컬 개발 서버를 인터넷에 공개하지 않음.
3. 사용자가 선택한 F0 정책에 맞춰 월별 문자/재생성 제한 및 실패 처리, FFmpeg 크기/시간/동시 작업 한도. 로그에 대본·키·음성 파일 기록 금지.
4. 정지 장면 기반 H.264/AAC MP4 내보내기를 우선 검증하고 Safari의 Web Audio/MediaRecorder 애니메이션 출력은 기기에서 별도 테스트. iOS 저장과 재생 확인.
5. 실제 한국어 여성 TTS와 자막 시간 검증 후, 사용자에게 운영비·한계·검증 결과 보고.

현재 버전은 로컬 전용으로 유지합니다. GitHub 브랜치 반영은 배포와 다르며 모바일 서비스 URL은 아직 없습니다.
