#!/usr/bin/env python3
"""
[주간 회고 + 다음 주 계획 자동 생성기]
- 옵시디언 daily note 5일치를 분석하여 주간 회고 자동 생성
- 완료율, 카테고리별 분석, 미완료 이월, 위임 현황 종합
- 다음 주 TOP 3 추천 및 일별 시간 배분 제안

사용법:
  python3 weekly_review.py                    (obsidian-sync/ 전체)
  python3 weekly_review.py --dir /path/to/md  (특정 폴더)
"""

import sys
import os
import re
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, os.path.dirname(__file__))
from obsidian_parser import load_week_notes, get_week_summary

TODAY = datetime.now().strftime("%y%m%d")

# 업무 카테고리 분류 키워드
CATEGORIES = {
    "와디즈": ["와디즈", "펀딩", "새소식", "리워드", "팔로워", "지지서명"],
    "홍보": ["아침인사", "SNS", "뉴스레터", "따능레터", "블로그", "스레드", "인스타", "홍보"],
    "강의": ["라이브", "강의", "수요특강", "VOD", "녹화", "보물창고"],
    "강사": ["강사", "커리큘럼", "피드백", "퀸리", "이지", "봄날의불곰", "유호", "봄불"],
    "따능AI": ["따능AI", "크레딧", "나라장터", "GS인증", "소프트웨어", "에듀집"],
    "AIAC": ["AIAC", "수요스터디", "운영진", "AI아티스트"],
    "재무": ["월급", "카드", "세금", "정산", "세금계산서", "현금영수증", "결제"],
    "운영": ["카톡방", "비번", "매뉴얼", "메일", "답변", "질문", "오픈채팅방", "점검"],
}


def categorize_task(content: str) -> str:
    """태스크 내용을 카테고리로 분류"""
    content_lower = content.lower()
    for category, keywords in CATEGORIES.items():
        for kw in keywords:
            if kw.lower() in content_lower:
                return category
    return "기타"


def generate_weekly_review(notes: list) -> str:
    """주간 회고 리포트 생성"""
    lines = []
    summary = get_week_summary(notes)

    date_range = f"{notes[0].date_code}~{notes[-1].date_code}" if notes else ""
    dow_range = f"{notes[0].day_of_week}~{notes[-1].day_of_week}" if notes else ""

    lines.append("=" * 60)
    lines.append(f"  📊 주간 회고 리포트")
    lines.append(f"  기간: {date_range} ({dow_range})")
    lines.append(f"  생성일: {TODAY}")
    lines.append("=" * 60)

    # ═══ 1. 전체 요약 ═══
    lines.append("")
    lines.append("━━━ 1. 전체 요약 ━━━")
    rate = summary["completion_rate"]
    bar_filled = int(rate / 5)
    bar_empty = 20 - bar_filled
    progress_bar = "█" * bar_filled + "░" * bar_empty

    lines.append(f"  완료율: {summary['done_tasks']}/{summary['total_tasks']} ({rate:.1f}%)")
    lines.append(f"  [{progress_bar}]")

    if rate >= 80:
        lines.append("  → 🏆 훌륭한 주였습니다!")
    elif rate >= 60:
        lines.append("  → 👍 양호합니다. 미완료 항목 점검 필요.")
    else:
        lines.append("  → ⚠️ 완료율이 낮습니다. 업무량 조절 또는 위임 확대 검토.")

    # ═══ 2. 일별 완료율 ═══
    lines.append("")
    lines.append("━━━ 2. 일별 완료율 ━━━")
    for note in notes:
        day_bar_len = int(note.completion_rate / 5)
        day_bar = "█" * day_bar_len + "░" * (20 - day_bar_len)
        lines.append(
            f"  {note.date_code}-{note.day_of_week} │ "
            f"[{day_bar}] {note.done_count}/{note.total_count} "
            f"({note.completion_rate:.0f}%)"
        )

    # ═══ 3. 카테고리별 분석 ═══
    lines.append("")
    lines.append("━━━ 3. 카테고리별 업무 분석 ━━━")

    cat_stats = defaultdict(lambda: {"done": 0, "total": 0})
    for note in notes:
        for task in note.tasks:
            cat = categorize_task(task.content)
            cat_stats[cat]["total"] += 1
            if task.done:
                cat_stats[cat]["done"] += 1

    # 총 업무량 기준 정렬
    sorted_cats = sorted(cat_stats.items(), key=lambda x: x[1]["total"], reverse=True)
    for cat, stats in sorted_cats:
        cat_rate = stats["done"] / stats["total"] * 100 if stats["total"] > 0 else 0
        lines.append(
            f"  {cat:<8} │ {stats['done']:>2}/{stats['total']:<2} ({cat_rate:>5.1f}%) "
            f"{'✅' if cat_rate >= 80 else '⚠️' if cat_rate >= 50 else '❌'}"
        )

    # ═══ 4. 위임 현황 ═══
    lines.append("")
    lines.append("━━━ 4. 위임 현황 ━━━")
    delegation_tasks = summary["delegation_tasks"]
    if delegation_tasks:
        done_d = sum(1 for t in delegation_tasks if t.done)
        pending_d = len(delegation_tasks) - done_d

        lines.append(f"  총 위임: {len(delegation_tasks)}건 │ 완료: {done_d}건 │ 미확인: {pending_d}건")

        # 담당자별
        by_assignee = defaultdict(list)
        for t in delegation_tasks:
            by_assignee[t.assignee or "미지정"].append(t)

        for assignee, tasks in by_assignee.items():
            a_done = sum(1 for t in tasks if t.done)
            a_pending = len(tasks) - a_done
            icon = "✅" if a_pending == 0 else "⚠️"
            lines.append(f"  {icon} {assignee}: {a_done}/{len(tasks)} 완료")
            for t in tasks:
                status = "✅" if t.done else "⬜"
                lines.append(f"      {status} {t.content}")
    else:
        lines.append("  위임 업무 없음 → 위임 확대 검토 필요")

    # ═══ 5. 미완료 이월 항목 ═══
    lines.append("")
    lines.append("━━━ 5. 미완료 → 다음 주 이월 검토 ━━━")
    undone = summary["undone_items"]
    if undone:
        # 위임 건과 직접 수행 건 분리
        delegate_undone = [(d, w, t) for d, w, t in undone if t.assignee]
        direct_undone = [(d, w, t) for d, w, t in undone if not t.assignee]

        if direct_undone:
            lines.append("  [직접 수행 미완료]")
            for date_code, dow, task in direct_undone:
                cat = categorize_task(task.content)
                lines.append(f"  ⬜ [{cat}] {task.content}")

        if delegate_undone:
            lines.append("  [위임 미확인]")
            for date_code, dow, task in delegate_undone:
                lines.append(f"  ⬜ [{task.assignee}] {task.content}")
    else:
        lines.append("  ✅ 모든 항목 완료! 깔끔한 마무리.")

    # ═══ 6. 이슈 정리 ═══
    if summary["issues"]:
        lines.append("")
        lines.append("━━━ 6. 이번 주 이슈 ━━━")
        for issue in summary["issues"]:
            lines.append(f"  📌 {issue}")

    # ═══ 7. 다음 주 TOP 3 추천 ═══
    lines.append("")
    lines.append("━━━ 7. 다음 주 TOP 3 추천 ━━━")
    next_week_candidates = _suggest_next_week(undone, cat_stats, delegation_tasks)
    for i, item in enumerate(next_week_candidates[:3], 1):
        lines.append(f"  {i}. {item}")

    # ═══ 8. 시간 배분 제안 ═══
    lines.append("")
    lines.append("━━━ 8. 다음 주 저녁 시간 배분 제안 ━━━")
    lines.append("  월(3h): 콘텐츠 제작 집중 (대응 X)")
    lines.append("  화(3h): 라이브 강의 (20:40~22:40) + 정리")
    lines.append("  수(3h): 수요스터디 + 주간회의 + 운영관리")
    lines.append("  목: PT 운동 → 저녁 업무 없음")
    lines.append("  금: 주간 회고 + 위임 결과 확인 + 다음 주 계획")

    return "\n".join(lines)


def _suggest_next_week(undone, cat_stats, delegation_tasks) -> list:
    """다음 주 TOP 3 추천 로직"""
    suggestions = []

    # 1. 미완료 이월 중 중요 건
    direct_undone = [t for _, _, t in undone if not t.assignee]
    if direct_undone:
        # 카테고리별로 미완료가 가장 많은 분야
        cat_undone_count = defaultdict(int)
        for t in direct_undone:
            cat = categorize_task(t.content)
            cat_undone_count[cat] += 1

        top_cat = max(cat_undone_count, key=cat_undone_count.get) if cat_undone_count else None
        if top_cat:
            suggestions.append(f"[이월] {top_cat} 분야 미완료 {cat_undone_count[top_cat]}건 처리")

    # 2. 위임 미확인 건 정리
    pending_delegation = [t for t in delegation_tasks if not t.done]
    if pending_delegation:
        assignees = set(t.assignee for t in pending_delegation if t.assignee)
        suggestions.append(f"[위임] {', '.join(assignees)} 결과 확인 및 피드백")

    # 3. 완료율이 낮은 카테고리 보강
    low_cats = [
        (cat, stats) for cat, stats in cat_stats.items()
        if stats["total"] > 0
        and (stats["done"] / stats["total"] * 100) < 60
        and cat != "기타"
    ]
    if low_cats:
        low_cat = min(low_cats, key=lambda x: x[1]["done"] / x[1]["total"])
        suggestions.append(f"[보강] {low_cat[0]} 분야 집중 (이번 주 완료율 낮음)")

    # 기본 추천
    if len(suggestions) < 3:
        defaults = [
            "정기 업무 안정화 (와디즈/카톡/메일 루틴)",
            "강사 관리 및 커리큘럼 점검",
            "따능AI 운영 및 개선사항 점검",
        ]
        for d in defaults:
            if len(suggestions) >= 3:
                break
            suggestions.append(d)

    return suggestions[:3]


def save_report(report: str, label: str = ""):
    """리포트를 reports/ 폴더에 저장"""
    reports_dir = os.path.join(os.path.dirname(__file__), "..", "reports")
    os.makedirs(reports_dir, exist_ok=True)
    filename = f"weekly-review-{TODAY}.md"
    filepath = os.path.join(reports_dir, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(report)
    return filepath


if __name__ == "__main__":
    directory = None
    if len(sys.argv) > 2 and sys.argv[1] == "--dir":
        directory = sys.argv[2]

    notes = load_week_notes(directory)
    if not notes:
        print("❌ obsidian-sync/ 폴더에 .md 파일이 없습니다.")
        print("   옵시디언에서 이번 주 daily note를 복사해주세요.")
        sys.exit(1)

    report = generate_weekly_review(notes)
    print(report)

    filepath = save_report(report)
    print(f"\n💾 리포트 저장: {filepath}")
