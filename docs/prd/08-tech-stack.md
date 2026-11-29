# 08. 기술 스택

| 제품 | 버전 | 최종 수정 | 관련 가설 |
|---|---|---|---|
| OnePick | 0.1 | 2026-11-29 | 전체 |

선택 원칙: ① 2주 내 첫 사용자 도달 ② 분석 이벤트 심기 쉬움 ③ Feature Flag 가능 ④ 팀이 이미 아는 것 ⑤ 무료/종량제 시작

가격·한도는 모두 **확인 필요**다. 아래 URL은 확인할 공식 페이지이며 확인일은 직접 확인 후 기입한다 (미확인 상태).

## 1. 아키텍처 개요

```mermaid
flowchart LR
  U[사용자] --> F[구글 폼 / 링크 - MS0~1]
  U --> W[웹 앱 Thymeleaf - MS2]
  F --> S[(구글 시트 이벤트)]
  W --> A[Spring Boot API]
  A --> D[(Postgres)]
  A -. 이유 문장 .-> L[LLM API]
  S --> G[GitHub Actions 집계]
  D --> G
  G --> I[GitHub Issue 알림]
```

## 2. 계층별 스택

| 계층 | 선택 | 선택 근거 (MVP 관점) | 검토한 대안 | 월 비용 (예상) | 리스크 / 전환 조건 |
|---|---|---|---|---|---|
| 프론트엔드 | MS0~MS1 구글 폼 + 메일 링크, MS2 Thymeleaf 서버 렌더 화면 | 원칙 ①: 폼은 개발 없이 당일 배포. Thymeleaf는 원칙 ④: 본인이 이미 사용 중이라 JS 프레임워크 학습 없이 2일 내 화면 구현 | React SPA (빌드·상태 관리 비용 큼), Notion 폼 (이벤트 수집 불가) | $0 — 확인 필요: https://support.google.com/docs | 폼 수정 UX가 한계에 부딪히면(입력 완료율 M4 < 50%) 앱으로 조기 전환 |
| 백엔드 / API | MS0~MS1 Google Apps Script 웹 앱, MS2 Spring Boot 3 (Java 21) | 원칙 ①②: Apps Script는 시트 수식·메일 발송·트리거를 코드 100줄 내로 처리. Spring Boot는 원칙 ④ | Node/Express (새 런타임 학습), Firebase Functions (시트 연동 번거로움) | $0 — 확인 필요: https://developers.google.com/apps-script/guides/services/quotas | Apps Script 일일 메일·실행 한도 초과 시 MS2 앱으로 이전 |
| 데이터 | MS0~MS1 구글 시트, MS2 Supabase Postgres | 원칙 ②⑤: 시트는 이벤트 시트·피벗 집계를 그대로 BML 로그에 인용 가능. Postgres는 Spring Data JPA와 호환되고 무료로 시작 | MySQL (무료 호스팅 부족), SQLite 파일 (Cloud Run 재시작 시 소실) | $0 — 확인 필요: https://supabase.com/pricing | 무료 한도·휴면 정책 초과 또는 사용자 100명 초과 시 유료 플랜 검토 |
| 인증 | MS0~MS1 사용자별 개인 링크 토큰(로그인 없음), MS2 Google OAuth2 로그인 | 원칙 ①④: 토큰 링크는 가입 단계가 없어 M4를 해치지 않음. OAuth2는 비밀번호 저장이 없고 Spring Security 경험이 있음 | 이메일·비밀번호 자체 인증 (보안·구현 비용), 매직 링크 직접 구현 | $0 — 확인 필요: https://developers.google.com/identity | 링크 공유로 타인이 접근하면 토큰 만료·재발급, OAuth 승인 지연 시 토큰 유지 |
| 호스팅 / 배포 | MS2 Google Cloud Run (Docker) | 원칙 ④⑤: 다른 과목 프로젝트에서 Docker·Cloud Run 배포를 이미 구성해 본 경험이 있음. 사용량 기반 과금 | Render·Railway (무료 한도 변동), 로컬 서버 (접근 불가) | $0~소액 — 확인 필요: https://cloud.google.com/run/pricing | 콜드 스타트로 2초 기준(04 §3)을 넘으면 최소 인스턴스 1 설정(비용 증가) |
| 분석 · 실험 | 자체 이벤트 기록 (시트 → MS2 events 테이블) + DB 설정 값 방식 Feature Flag | 원칙 ②③: 이벤트 7종만 필요해 외부 SaaS 없이 충분. Feature Flag는 설정 행 하나로 사용자별 50% 배정 | PostHog (코호트·플래그 내장이나 가입·SDK 학습 필요), Amplitude (무료 한도 확인 필요) | $0 | 코호트·퍼널 분석이 시트로 감당 안 되면(사용자 50명 초과) PostHog 도입 |
| CI/CD | GitHub Actions | 원칙 ④⑤: PRD 검증(validate-prd.yml)과 같은 도구로 빌드·일일 지표 집계까지 처리. 강의의 메트릭 수집·Feature Flag 실험과 직접 연결 | Jenkins (운영 부담), 수동 배포 (재현 불가) | $0 — 확인 필요: https://github.com/pricing | 무료 실행 분 소진 시 집계 주기를 일 1회에서 주 2회로 축소 |
| AI / LLM | MS2 LLM API로 한 줄 이유 문장 생성 (점수 구성 요소를 입력으로 받음) | 원칙 ⑤: 이유 한 줄은 짧은 입력·출력이라 무료 등급으로 충분. 점수 자체는 규칙으로 계산해 LLM이 순위를 바꾸지 못하게 함 | 템플릿 문장만 사용 (비용 0이나 문장이 단조로움), 전부 LLM이 판단 (설명 불가능·재현 불가) | $0 — 확인 필요: https://ai.google.dev/gemini-api/docs/pricing | 무료 한도 초과 또는 이유 문장이 사실과 다르면 템플릿으로 되돌림 |

### ADR-1: 추천 점수는 규칙으로 계산하고 LLM은 이유 문장만 쓴다
- 상황: 순위를 LLM에 맡기면 같은 입력도 결과가 흔들리고 이유가 사후 합리화가 되기 쉽다.
- 결정: 점수와 1순위는 공개 규칙(반영 비중 ÷ 남은 일수 × 미룬 횟수 보정)으로 계산하고, LLM은 이미 정해진 결과의 한 줄 이유만 쓴다.
- 결과: 같은 입력은 항상 같은 1순위가 나와 H2 측정이 재현되고, 이유가 틀렸는지 점수 구성 요소로 검증할 수 있다.
- 되돌릴 조건: 규칙 기반 추천의 착수율 M2가 연속 2사이클 30% 미만이고 거절 사유가 "내 사정과 안 맞음"이 다수일 때 학습형 추천 검토.

### ADR-2: MS0~MS1은 코드 없는 Wizard of Oz로 시작한다
- 상황: 앱 개발에 주 16시간 중 대부분을 쓰면 첫 학습이 2주 이상 늦어진다.
- 결정: 구글 폼·시트·메일과 Apps Script 100줄 이내로 H2·H4·H3를 먼저 검증하고 앱은 MS2에서 만든다.
- 결과: 구축 3영업일(MS0 2일 + MS1 1일) 안에 5일짜리 실험 2회를 돌릴 수 있다.
- 되돌릴 조건: 시트 이벤트 기록의 누락·오류가 지표를 왜곡하거나 사용자 20명을 넘으면 앱으로 조기 전환.

## 3. 분석 · 실험 · Feature Flag

- 이벤트 수집: 구글 시트 이벤트 시트(MS0~MS1) → 앱 이벤트 테이블(MS2) — `04-requirements.md` §3 이벤트 표 기준
- Feature Flag: DB·시트의 설정 행 — 노출 비율 50% / 대상 MS2 참가자 (이유 표시 유무 A/B)
- 일일 지표 수집: GitHub Actions `.github/workflows/metrics.yml` — 임계값(`06-experiment-plan.md` §3) 미달 시 Issue 자동 생성
- 코호트: 첫 입력 주차 기준 리텐션 (5일 창)

## 4. 지금 하지 않을 것

| 하지 않을 것 | 다시 검토할 조건 |
|---|---|
| 네이티브 모바일 앱 (iOS·Android) | M3 달성 후 사용자의 "앱이 아니라서 안 연다" 사유가 가장 많을 때 |
| 자체 회원가입·비밀번호 인증 | 구글 계정 없는 사용자가 10% 이상일 때 |
| 마이크로서비스·별도 추천 서버 | 일일 활성 사용자 500명 이상 또는 추천 계산이 2초를 넘을 때 |
| 학습형(머신러닝) 추천 모델 | ADR-1의 되돌릴 조건 충족 시 |
| 캘린더·학교 시스템 연동 | M4 < 50% (P3 실행 결정 시) |
| 결제·구독 | H1~H4 통과 후 M6 응답 근거로 재검토 |
