# 08. 기술 스택

| 제품 | 버전 | 최종 수정 | 관련 가설 |
|---|---|---|---|
| OnePick | 0.2 | 2026-11-30 | 전체 |

선택 원칙: ① 2주 내 첫 사용자 도달 ② 분석 이벤트 심기 쉬움 ③ Feature Flag 가능 ④ 무료/종량제 시작. (원칙 "팀이 이미 아는 것"은 사용자가 아는 기술을 직접 말하지 않아 근거로 쓰지 않았다. 아래 선택은 **사용자의 숙련도와 무관하게 MVP 원칙으로만 고른 제안**이며, 사용자가 확정한다.)

## 1. 아키텍처 개요

```mermaid
flowchart LR
  U[사용자] --> FM[구글 폼 MS0 / 웹 앱 MS2]
  FM --> DB[(구글 시트 MS0~MS1 / Postgres MS2)]
  DB --> AS[Apps Script 일일 발송 MS1]
  FM -. 이벤트 .-> AN[시트 이벤트 탭 MS0~MS1 / PostHog MS2]
```

## 2. 계층별 스택

가격·한도는 2026-11-30에 각 공식 페이지를 조회한 값이다(표기: 값 — 출처 URL, 조회일). 조회하지 못했거나 페이지에 없던 항목은 "확인 필요"로 남겼다. 페이지에 "마지막 수정일"이 없는 곳이 많아 확인일은 조회한 날이다.

| 계층 | 선택 | 선택 근거 (MVP 관점) | 검토한 대안 | 월 비용 (예상) | 리스크 / 전환 조건 |
|---|---|---|---|---|---|
| 프론트엔드 | MS0~MS1 구글 폼, MS2 Next.js (React) | ① 폼은 구축 3시간으로 첫 사용자에 가장 빠르게 도달. 웹 앱은 컴포넌트로 입력·카드 화면을 짧게 구현 | Flutter(웹 번들이 무겁다), 순수 HTML(상태 관리가 번거롭다) | $0, 구글 폼·시트 이용 조건(support.google.com/docs) | 폼은 항목 조건부 표시가 제한적 → H4 입력 UX 문제가 확인되면 MS2에서 웹 앱으로 전환 |
| 백엔드 / API | MS0~MS1 시트 수식·Apps Script, MS2 Next.js API 라우트 | ① 점수식이 단순해 별도 서버 없이 같은 프로젝트의 함수로 충분 | Spring Boot(별도 서버·배포가 늘어난다), Firebase Functions | $0 (https://github.com/vercel/next.js/blob/canary/license.md)— Vercel Hobby "$0/mo", 함수 호출 월 100만 회 포함 (vercel.com/pricing, 2026-11-30). Apps Script는 별도 요금 언급 없음 | Hobby는 한도 초과 시 추가 구매 불가 → 호출이 월 100만 회에 가까워지면 서버 분리. **Apps Script 메일 수신자 하루 100명(개인 계정) / 1,500명(Workspace)**, 트리거 총 실행 시간 개인 90분/일 (developers.google.com/apps-script/guides/services/quotas, 2026-11-30) → MS2 실제 사용자 100명을 넘으면 발송 채널 전환(P3) |
| 데이터 | MS0~MS1 구글 시트, MS2 Supabase Postgres | ① 시트는 수동 확인이 가능하고, Postgres는 이벤트와 사용자별 조회가 쉽다 | Firestore(쿼리 제약), SQLite(호스팅 연결이 번거롭다) | $0 (Free 플랜 "from $0/month") — DB 500MB, 저장소 1GB, 전송 5GB, 활성 프로젝트 2개 포함 (supabase.com/pricing, 2026-11-30). Pro는 "from $25/month" | **"Free projects are paused after 1 week of inactivity"** → 실제 사용자 모집 중 1주 이상 접속이 없으면 서비스가 멈출 수 있으므로 주 1회 접속 확인 또는 Pro 전환. 한도 초과 시 유료 전환 |
| 인증 | MS2 Supabase Auth 이메일 링크 | ① 최소 동작 조건(사용자 구분)만 충족, 비밀번호 저장 없음 | 자체 구현(보안 부담), 소셜 로그인(앱 등록 절차) | $0 — 월간 활성 사용자 50,000 포함 (supabase.com/pricing, 2026-11-30). 목표 사용자 10~100명 규모라 한도에 한참 못 미침 | 학교 메일 도메인 메일이 스팸 처리되면 다른 로그인 방식으로 전환 |
| 호스팅 / 배포 | Vercel | ① git push로 배포되어 첫 사용자까지 가장 빠르다 | Cloud Run(컨테이너 설정이 늘어난다), Netlify | $0 (Hobby "$0/mo") — 데이터 전송 100GB/월, 함수 호출 100만/월 포함 (vercel.com/pricing, 2026-11-30) | **약관 4항: "You shall only use the Services under a Hobby plan for your personal or non-commercial use."** (vercel.com/legal/terms, 2026-10-19 개정 표기, 조회 2026-11-30) → 과제·학내 실험은 해당하나 수익화(M6 이후)하면 Pro($20/mo)로 전환. Hobby는 한도 초과 시 추가 구매 불가 |
| 분석 · 실험 | MS0~MS1 시트 이벤트 탭, MS2 PostHog | ② 이벤트 심기 쉽고 ③ Feature Flag와 코호트가 한 도구에서 가능 | GA4(Feature Flag 없음), Amplitude | $0 — 제품 분석 이벤트 "First 1 million events per month are free", 초과 시 이벤트당 $0.000015 (posthog.com/docs/product-analytics/start-here, 2026-11-30). | Feature Flag 무료 범위가 확인되지 않으면 MS2의 이유 문장 50% 노출 실험이 불가능할 수 있음 → 확인 후 불가하면 코드 내 비율 분기로 대체. 이벤트 한도 초과 시 샘플링 |
| CI/CD | GitHub Actions | ① 코드와 같은 저장소에 `.github/workflows/metrics.yml`만 추가하면 되어 별도 CI 설정이 필요 없다 | 외부 CI(설정이 늘어난다) | $0 — 공개 저장소의 표준 러너는 무료. GitHub Free 비공개 저장소는 분이 아니라 **월 $12 상당의 포함 사용량**이고, 초과 시 Linux 2코어 $0.006/분 (docs.github.com/en/billing/managing-billing-for-your-products/managing-billing-for-github-actions/about-billing-for-github-actions, 2026-11-30) | 저장소가 비공개이고 일 1회 집계라 포함 사용량 안에 들 것으로 보이나 사용량은 미측정 → 초과 시 집계 주기 축소 |
| AI (이유 문장) | MS2 LLM API 1개 | ① 이유 문장만 생성하고 점수는 규칙으로 계산해 환각 영향을 줄인다 | 규칙 템플릿만 사용(비용 0, 문장이 단조롭다) | 월 약 $0.03 (추정) — Claude Haiku 5.5 입력 $0.10 / 출력 $0.50 per MTok, 프롬프트 10만 토큰 이하 (platform.claude.com/docs/en/about-claude/pricing, 2026-11-30). 추정 가정: 사용자 10명 × 30일 × 1회, 입력 500·출력 100토큰(가정치, 미측정). 모델은 확정하지 않음 | 실패·지연 시 규칙 템플릿으로 대체(04 FR4). 사용자 입력이 외부 API로 나가므로 개인정보 고지 필요 |

### ADR-1: 점수는 규칙으로 계산하고 LLM은 이유 문장에만 쓴다
- 상황: "왜 이게 1순위인가"를 자연스러운 문장으로 보여 주고 싶지만, 점수를 LLM에 맡기면 같은 입력에서 결과가 달라질 수 있다.
- 결정: 03 §1의 식으로 점수를 계산하고, LLM은 계산 결과에서 이유를 문장으로 바꾸는 역할만 한다.
- 결과: 같은 입력은 항상 같은 1순위가 나와 M2 측정이 재현 가능하다. LLM 호출 실패가 추천을 막지 않는다.
- 되돌릴 조건: 규칙 템플릿 이유와 LLM 이유의 착수율(M2) 차이가 Feature Flag 실험에서 없으면 LLM을 제거한다.

### ADR-2: MS0~MS1은 구글 폼·시트·Apps Script로 한다
- 상황: H2·H4·H3는 행동 가설이라 앱 없이도 검증할 수 있고, 앱 구축은 28시간이 든다.
- 결정: 웹 앱은 H3 자동 운영이 확인된 뒤 MS2에서 만든다.
- 결과: MS0~MS1 구축 합계 24시간(3영업일), 비용 0원.
- 되돌릴 조건: 폼의 입력 UX 때문에 M4가 50% 미만이면 MS2 웹 앱 구축을 앞당긴다.

## 3. 분석 · 실험 · Feature Flag

- 이벤트 수집: MS0~MS1 시트 이벤트 탭, MS2부터 PostHog — `04-requirements.md` §3 이벤트 표 기준
- Feature Flag: PostHog — 노출 비율 50%(이유 문장 LLM 대 규칙 템플릿) / 대상 MS2 실제 사용자
- 일일 지표 수집: GitHub Actions `.github/workflows/metrics.yml` — 임계값 미달 시 Issue 자동 생성 (MS2부터)
- 코호트: 첫 세션 시작 주 기준 5일 리텐션

## 4. 지금 하지 않을 것

| 하지 않을 것 | 다시 검토할 조건 |
|---|---|
| 자체 인증·비밀번호 저장 | 이메일 링크 로그인으로 M4가 70% 미만이고 원인이 로그인일 때 |
| 네이티브 앱·푸시 알림 | M3가 20% 미만이고 사유가 "알림을 못 봄"일 때 (P3 검토와 함께) |
| 캘린더·LMS 연동 | M4가 50% 미만이고 사유가 "입력이 번거로움"일 때 |
| 별도 백엔드 서버 | 일일 활성 사용자가 무료 티어 한도의 70%를 넘을 때 |
