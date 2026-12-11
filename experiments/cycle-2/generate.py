#!/usr/bin/env python3
"""Cycle 2 가상 데이터 생성기 (E4: H3, 지표 M3).

파라미터는 README.md 에 사전 고정되어 있다. 이 파일은 그 값을 코드로 옮긴 것이므로
README 와 다르게 바꾸지 않는다. 같은 SEED 면 항상 같은 결과가 나온다.

사용법: python experiments/cycle-2/generate.py   (이미 생성돼 있으면 --force 가 있어야 다시 만든다)
출력:   events.csv, summary.md (이 파일과 같은 폴더)
"""
import csv
import random
import sys
from pathlib import Path

SEED = 20261211
DAYS = 5

# (ID, 유형, 하루 열어볼 기본 확률)
PARTICIPANTS = [
    ("A", "전공 몰입형", 0.90),
    ("B", "성실 계획형", 0.85),
    ("C", "팀플 중심형", 0.65),
    ("D", "평균형", 0.65),
    ("E", "평균형", 0.55),
    ("F", "바쁜 아르바이트형", 0.45),
    ("G", "즉흥형", 0.35),
    ("H", "회의적", 0.20),
]
ENGAGEMENT = [1.00, 0.90, 0.80, 0.70, 0.65]  # D1~D5

M3_PASS, M3_FAIL = 0.40, 0.20  # docs/prd/06-experiment-plan.md §3
MIN_DAYS = 3

OUT_DIR = Path(__file__).resolve().parent
EVENTS_CSV = OUT_DIR / "events.csv"
SUMMARY_MD = OUT_DIR / "summary.md"
FIELDS = ["participant", "day", "event", "item_id"]


def generate():
    rng = random.Random(SEED)
    rows = []
    for pid, _type, base_p in PARTICIPANTS:
        for d in range(DAYS):
            day = f"D{d + 1}"
            item = f"{pid}-T{(d % 3) + 1}"
            rows.append([pid, day, "pick_shown", item])
            if rng.random() < base_p * ENGAGEMENT[d]:
                rows.append([pid, day, "pick_opened", item])
    return rows


def summarize(rows):
    n = len(PARTICIPANTS)
    days_open = {pid: len({r[1] for r in rows if r[0] == pid and r[2] == "pick_opened"})
                 for pid, *_ in PARTICIPANTS}
    achieved = sum(1 for v in days_open.values() if v >= MIN_DAYS)
    m3 = achieved / n
    zone = "통과" if m3 >= M3_PASS else ("실패" if m3 < M3_FAIL else "회색 지대")
    lines = [
        "# Cycle 2 요약 (가상 데이터)",
        "",
        "이 수치는 README.md 의 파라미터와 seed로 만든 **가상 데이터**에서 계산한 값이며 실제 행동 증거가 아니다.",
        "",
        "| 지표 | 값 | 임계값 (통과 / 실패) | 구간 |",
        "|---|---|---|---|",
        f"| M3 5일 중 3일 이상 재방문 | {m3:.1%} ({achieved}/{n}) | ≥ {M3_PASS:.0%} / < {M3_FAIL:.0%} | {zone} |",
        "",
        "## 참가자별 연 날짜 수 (5일 중)",
        "",
        "| 참가자 | 유형 | 연 날짜 | 3일 이상 |",
        "|---|---|---|---|",
    ]
    for pid, ptype, _p in PARTICIPANTS:
        v = days_open[pid]
        lines.append(f"| {pid} | {ptype} | {v} | {'O' if v >= MIN_DAYS else 'X'} |")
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
