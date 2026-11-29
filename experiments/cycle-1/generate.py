#!/usr/bin/env python3
"""Cycle 1 가상 데이터 생성기 (E1: H2, E2: H4).

파라미터는 README.md 에 사전 고정되어 있다. 이 파일은 그 값을 코드로 옮긴 것이므로
README 와 다르게 바꾸지 않는다. 같은 SEED 면 항상 같은 결과가 나온다.

사용법: python experiments/cycle-1/generate.py   (이미 생성돼 있으면 --force 가 있어야 다시 만든다)
출력:   events.csv, summary.md (이 파일과 같은 폴더)
"""
import csv
import random
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 고정 파라미터 (README.md 와 동일)
# ---------------------------------------------------------------------------
SEED = 20261129
DAYS = 5

# (ID, 유형, 입력 완료 확률, 추천 동의도)
PARTICIPANTS = [
    ("A", "전공 몰입형", 0.95, 0.80),
    ("B", "성실 계획형", 0.90, 0.75),
    ("C", "팀플 중심형", 0.85, 0.60),
    ("D", "평균형", 0.80, 0.60),
    ("E", "평균형", 0.75, 0.55),
    ("F", "바쁜 아르바이트형", 0.60, 0.45),
    ("G", "즉흥형", 0.50, 0.35),
    ("H", "회의적", 0.40, 0.25),
]
ENGAGEMENT = [1.00, 0.95, 0.90, 0.85, 0.80]  # D1~D5
P_COMPLETE_AFTER_START = 0.80  # 강의 Section 10 완료율
P_SKIP_GIVEN_NOT_START = 0.60
P_OPEN_GIVEN_IGNORED = 0.70

# (사유 코드, 가중치, 가상 코멘트 문장 틀)
SKIP_REASONS = [
    ("weight_wrong", 0.25, [
        "이 과목은 비중을 잘못 적은 것 같아서 순서가 이상하다.",
        "중요도를 ★2로 뒀는데 사실 이 과목이 더 중요하다.",
    ]),
    ("other_urgent", 0.35, [
        "오늘은 내일 제출인 다른 일이 더 급해서 미뤘다.",
        "팀플 일정이 갑자기 잡혀서 그걸 먼저 해야 했다.",
    ]),
    ("time_mismatch", 0.25, [
        "지금 시간으로는 이걸 끝낼 수 없어서 짧은 일부터 했다.",
        "공강이 짧아서 예상 시간이 긴 일은 시작하기 어려웠다.",
    ]),
    ("dont_want", 0.15, [
        "추천은 이해되는데 오늘은 그냥 하기 싫었다.",
        "이유는 맞지만 기분이 안 내켜서 넘겼다.",
    ]),
]

# 임계값 (docs/prd/06-experiment-plan.md §3)
M2_PASS, M2_FAIL = 0.50, 0.30
M4_PASS, M4_FAIL = 0.70, 0.50
G1_MIN = 0.60

OUT_DIR = Path(__file__).resolve().parent
EVENTS_CSV = OUT_DIR / "events.csv"
SUMMARY_MD = OUT_DIR / "summary.md"
FIELDS = ["participant", "day", "event", "item_id", "reason_code", "comment"]


def weighted_choice(rng: random.Random, options):
    r = rng.random() * sum(w for _, w, _ in options)
    acc = 0.0
    for opt in options:
        acc += opt[1]
        if r < acc:
            return opt
    return options[-1]


def generate():
    rng = random.Random(SEED)
    rows = []
    for pid, _type, input_p, agree_p in PARTICIPANTS:
        # D0: 첫 세션 입력 (M4)
        complete = rng.random() < input_p
        n_tasks = 3 if complete else rng.choice([1, 2])
        for k in range(n_tasks):
            rows.append([pid, "D0", "task_added", f"{pid}-T{k + 1}", "", ""])
        # D1~D5: 추천 노출과 반응 (M2, G1)
        for d in range(DAYS):
            day = f"D{d + 1}"
            item = f"{pid}-T{(d % 3) + 1}"
            rows.append([pid, day, "pick_shown", item, "", ""])
            if rng.random() < agree_p * ENGAGEMENT[d]:
                rows.append([pid, day, "pick_opened", item, "", ""])
                rows.append([pid, day, "pick_started", item, "", ""])
                if rng.random() < P_COMPLETE_AFTER_START:
                    rows.append([pid, day, "task_completed", item, "", ""])
            elif rng.random() < P_SKIP_GIVEN_NOT_START:
                code, _w, comments = weighted_choice(rng, SKIP_REASONS)
                rows.append([pid, day, "pick_opened", item, "", ""])
                rows.append([pid, day, "pick_skipped", item, code, "[가상] " + rng.choice(comments)])
            elif rng.random() < P_OPEN_GIVEN_IGNORED:
                rows.append([pid, day, "pick_opened", item, "", ""])
    return rows


def summarize(rows):
    def count(ev):
        return sum(1 for r in rows if r[2] == ev)

    shown, started = count("pick_shown"), count("pick_started")
    completed, skipped = count("task_completed"), count("pick_skipped")
    added = {}
    for r in rows:
        if r[2] == "task_added":
            added[r[0]] = added.get(r[0], 0) + 1
    n = len(PARTICIPANTS)
    m4_done = sum(1 for pid, *_ in PARTICIPANTS if added.get(pid, 0) >= 3)
    m2 = started / shown if shown else 0.0
    m4 = m4_done / n
    g1 = completed / started if started else 0.0

    def zone(v, ok, bad):
        return "통과" if v >= ok else ("실패" if v < bad else "회색 지대")

    lines = [
        "# Cycle 1 요약 (가상 데이터)",
        "",
        "이 수치는 README.md 의 파라미터와 seed로 만든 **가상 데이터**에서 계산한 값이며 실제 행동 증거가 아니다.",
        "",
        "| 지표 | 값 | 임계값 (통과 / 실패) | 구간 |",
        "|---|---|---|---|",
        f"| M2 1순위 착수율 | {m2:.1%} ({started}/{shown}) | ≥ {M2_PASS:.0%} / < {M2_FAIL:.0%} | {zone(m2, M2_PASS, M2_FAIL)} |",
        f"| M4 첫 세션 입력 완료율 | {m4:.1%} ({m4_done}/{n}) | ≥ {M4_PASS:.0%} / < {M4_FAIL:.0%} | {zone(m4, M4_PASS, M4_FAIL)} |",
        f"| G1 착수 후 당일 완료율 | {g1:.1%} ({completed}/{started}) | ≥ {G1_MIN:.0%} | {'충족' if g1 >= G1_MIN else '미달'} |",
        "",
        f"- 거절(pick_skipped): {skipped}건",
        "",
        "## 거절 사유 분포",
        "",
        "| 사유 코드 | 건수 |",
        "|---|---|",
    ]
    reasons = {}
    for r in rows:
        if r[2] == "pick_skipped":
            reasons[r[4]] = reasons.get(r[4], 0) + 1
    for code, _w, _c in SKIP_REASONS:
        lines.append(f"| {code} | {reasons.get(code, 0)} |")
    lines += [
        "",
        "## 참가자별 착수 건수 (5일)",
        "",
        "| 참가자 | 유형 | 입력 | 착수 |",
        "|---|---|---|---|",
    ]
    for pid, ptype, _i, _a in PARTICIPANTS:
        st = sum(1 for r in rows if r[0] == pid and r[2] == "pick_started")
        lines.append(f"| {pid} | {ptype} | {added.get(pid, 0)}개 | {st} |")
    lines += [
        "",
        "결정(Persevere / Pivot / 재실험)은 사람이 `docs/prd/11-bml-log.md` 에 기록한다. 가상 데이터이므로 통과해도 '조건부 Persevere' 로만 기록한다.",
        "",
    ]
    return "\n".join(lines)


def main(argv):
    if EVENTS_CSV.exists() and "--force" not in argv:
        print("events.csv 가 이미 있습니다. 재생성하려면 --force 를 붙이고, 이유를 11-bml-log 검토 메모에 남기세요.")
        return 1
    rows = generate()
    with EVENTS_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(rows)
    SUMMARY_MD.write_text(summarize(rows), encoding="utf-8")
    print(f"생성 완료: {EVENTS_CSV.name} ({len(rows)}행), {SUMMARY_MD.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
