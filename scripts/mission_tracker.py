#!/usr/bin/env python3
"""
[스크립트 4] 수강생 미션 확인 + 포인트/크레딧 정산 보조
- CSV 또는 텍스트 입력으로 미션 완료 현황 분석
- 패키지별 포인트/크레딧 자동 계산
- 전문가 전환 유도 대상자 추출
- 정산 리포트 생성

사용법:
  python3 mission_tracker.py <미션현황.csv>
  python3 mission_tracker.py --sample  (샘플로 테스트)
"""

import sys
import os
import csv
import io
from datetime import datetime
from collections import defaultdict

TODAY = datetime.now().strftime("%y%m%d")

# 따능스쿨 포인트/크레딧 정책
REWARD_POLICY = {
    "스타터": {
        "mission_point": 300,
        "mission_credit": 0,
        "review_bonus_point": 200,
        "review_bonus_credit": 0,
    },
    "챌린저": {
        "mission_point": 500,
        "mission_credit": 5,
        "review_bonus_point": 300,
        "review_bonus_credit": 5,
    },
    "전문가": {
        "mission_point": 500,
        "mission_credit": 10,
        "review_bonus_point": 500,
        "review_bonus_credit": 10,
    },
}


def parse_mission_csv(filepath_or_content: str) -> list:
    """미션 현황 CSV 파싱

    CSV 형식:
    이름,패키지,1주차,2주차,3주차,4주차,후기
    홍길동,챌린저,O,O,O,X,O
    김민수,전문가,O,O,O,O,O
    """
    if os.path.isfile(filepath_or_content):
        with open(filepath_or_content, "r", encoding="utf-8") as f:
            content = f.read()
    else:
        content = filepath_or_content

    reader = csv.DictReader(io.StringIO(content))
    students = []
    for row in reader:
        name = row.get("이름", "").strip()
        package = row.get("패키지", "").strip()
        if not name:
            continue

        # 주차별 미션 완료 여부 수집
        missions = {}
        review = False
        for key, value in row.items():
            key = key.strip()
            if "주차" in key:
                missions[key] = value.strip().upper() in ("O", "V", "✅", "완료", "1", "TRUE")
            elif key == "후기":
                review = value.strip().upper() in ("O", "V", "✅", "완료", "1", "TRUE")

        students.append({
            "name": name,
            "package": package,
            "missions": missions,
            "review": review,
            "mission_done": sum(1 for v in missions.values() if v),
            "mission_total": len(missions),
        })

    return students


def calculate_rewards(students: list) -> list:
    """학생별 포인트/크레딧 정산"""
    results = []
    for s in students:
        pkg = s["package"]
        policy = REWARD_POLICY.get(pkg, REWARD_POLICY["스타터"])

        total_point = s["mission_done"] * policy["mission_point"]
        total_credit = s["mission_done"] * policy["mission_credit"]

        if s["review"]:
            total_point += policy["review_bonus_point"]
            total_credit += policy["review_bonus_credit"]

        completion_rate = (
            s["mission_done"] / s["mission_total"] * 100
            if s["mission_total"] > 0 else 0
        )

        results.append({
            **s,
            "total_point": total_point,
            "total_credit": total_credit,
            "completion_rate": completion_rate,
        })

    return results


def generate_report(results: list, week_label: str = "") -> str:
    """정산 리포트 생성"""
    lines = []
    lines.append("=" * 60)
    lines.append(f"  📊 수강생 미션 정산 리포트")
    if week_label:
        lines.append(f"  {week_label}")
    lines.append(f"  생성일: {TODAY}")
    lines.append("=" * 60)

    # 패키지별 분류
    by_package = defaultdict(list)
    for r in results:
        by_package[r["package"]].append(r)

    grand_total_point = 0
    grand_total_credit = 0

    for pkg in ["전문가", "챌린저", "스타터"]:
        students = by_package.get(pkg, [])
        if not students:
            continue

        lines.append(f"\n▸ {pkg} 패키지 ({len(students)}명)")
        lines.append("─" * 60)
        lines.append(f"  {'이름':<8} {'미션':<10} {'후기':<6} {'포인트':>8} {'크레딧':>8} {'완료율':>8}")
        lines.append("  " + "─" * 54)

        for s in sorted(students, key=lambda x: x["completion_rate"], reverse=True):
            mission_str = f"{s['mission_done']}/{s['mission_total']}"
            review_str = "✅" if s["review"] else "—"
            rate_str = f"{s['completion_rate']:.0f}%"
            lines.append(
                f"  {s['name']:<8} {mission_str:<10} {review_str:<6} "
                f"{s['total_point']:>7}p {s['total_credit']:>7}c {rate_str:>7}"
            )
            grand_total_point += s["total_point"]
            grand_total_credit += s["total_credit"]

    # 총합
    lines.append("")
    lines.append("═" * 60)
    lines.append(f"  총 지급 예정: {grand_total_point:,}p + {grand_total_credit:,}c")
    lines.append(f"  대상 인원: {len(results)}명")
    lines.append("═" * 60)

    # 미제출자 (독려 대상)
    incomplete = [r for r in results if r["completion_rate"] < 100]
    if incomplete:
        lines.append("")
        lines.append("⚠️  미션 미완료 → 독려 메시지 발송 대상")
        lines.append("─" * 60)
        for s in sorted(incomplete, key=lambda x: x["completion_rate"]):
            missing = [
                wk for wk, done in s["missions"].items() if not done
            ]
            lines.append(
                f"  {s['name']} ({s['package']}) — 미완료: {', '.join(missing)}"
            )

    # 전문가 전환 유도 대상
    upgrade_candidates = [
        r for r in results
        if r["package"] == "챌린저"
        and r["completion_rate"] >= 75
    ]
    if upgrade_candidates:
        lines.append("")
        lines.append("💎 전문가 패키지 전환 유도 대상 (챌린저 중 완료율 75%+)")
        lines.append("─" * 60)
        for s in upgrade_candidates:
            lines.append(
                f"  {s['name']} — 완료율 {s['completion_rate']:.0f}% "
                f"→ 전문가 전환 시 수익화 + 크레딧 2배 혜택 안내"
            )

    # 후기 미작성자
    no_review = [r for r in results if not r["review"]]
    if no_review:
        lines.append("")
        lines.append("📝 후기 미작성자 (보너스 포인트/크레딧 안내)")
        lines.append("─" * 60)
        for s in no_review:
            policy = REWARD_POLICY.get(s["package"], REWARD_POLICY["스타터"])
            lines.append(
                f"  {s['name']} ({s['package']}) — "
                f"후기 작성 시 +{policy['review_bonus_point']}p, "
                f"+{policy['review_bonus_credit']}c 추가"
            )

    return "\n".join(lines)


def save_report(report: str, label: str = ""):
    """리포트를 reports/ 폴더에 저장"""
    reports_dir = os.path.join(os.path.dirname(__file__), "..", "reports")
    os.makedirs(reports_dir, exist_ok=True)
    safe_label = label.replace(" ", "_") if label else TODAY
    filename = f"mission-report-{safe_label}.md"
    filepath = os.path.join(reports_dir, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(report)
    return filepath


# 샘플 데이터
SAMPLE_CSV = """이름,패키지,1주차,2주차,3주차,4주차,후기
홍길동,챌린저,O,O,O,X,O
김민수,전문가,O,O,O,O,O
이영희,챌린저,O,O,X,X,X
박지수,전문가,O,O,O,O,X
최예은,스타터,O,O,O,O,O
정하나,챌린저,O,O,O,O,O
김태리,스타터,O,X,X,X,X
오세훈,챌린저,O,O,O,O,X
한소희,전문가,O,O,X,O,O
윤서준,챌린저,X,X,X,X,X"""


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--sample":
        students = parse_mission_csv(SAMPLE_CSV)
        week_label = "8기 4주차 (샘플)"
    elif len(sys.argv) > 1:
        filepath = sys.argv[1]
        week_label = sys.argv[2] if len(sys.argv) > 2 else ""
        students = parse_mission_csv(filepath)
    else:
        print("사용법:")
        print("  python3 mission_tracker.py <미션현황.csv> [주차라벨]")
        print("  python3 mission_tracker.py --sample")
        print("")
        print("CSV 형식:")
        print("  이름,패키지,1주차,2주차,3주차,4주차,후기")
        print("  홍길동,챌린저,O,O,O,X,O")
        sys.exit(0)

    results = calculate_rewards(students)
    report = generate_report(results, week_label)
    print(report)

    filepath = save_report(report, week_label)
    print(f"\n💾 리포트 저장: {filepath}")
