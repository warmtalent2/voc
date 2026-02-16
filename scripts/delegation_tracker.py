#!/usr/bin/env python3
"""
[스크립트 1] 위임 업무 추적기
- 옵시디언 daily note에서 위임(🤝) 항목을 추출
- 담당자별 현황 대시보드 생성
- 마감 임박/초과 건 알림
- 다음 주 확인 필요 항목 리스트 생성
"""

import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))
from obsidian_parser import load_week_notes, get_week_summary, Task

TODAY = datetime.now().strftime("%y%m%d")

# 따능스쿨 위임 담당자 목록
KNOWN_ASSIGNEES = {
    "영광": "운영매니저 (아침인사/SNS/편집)",
    "지놀": "이사 (재무/전자책/카드뉴스/PD)",
    "지니": "따능AI 개발/운영",
    "처형": "블로그/전자책/세금계산서",
    "이지": "강사 (외부강의/전자책/챌린지)",
    "퀸리": "강사 (커리큘럼/강의)",
}


def generate_delegation_report(notes: list) -> str:
    """위임 업무 추적 리포트 생성"""
    lines = []
    lines.append("=" * 56)
    lines.append("  🤝 위임 업무 추적 대시보드")
    lines.append(f"  기간: {notes[0].date_code}~{notes[-1].date_code}" if notes else "")
    lines.append("=" * 56)

    # 전체 위임 태스크 수집
    all_delegation = []
    for note in notes:
        for task in note.delegation_tasks:
            all_delegation.append({
                "date": note.date_code,
                "dow": note.day_of_week,
                "task": task,
            })

    if not all_delegation:
        lines.append("\n  이번 주 위임 업무가 없습니다.")
        return "\n".join(lines)

    # 담당자별 분류
    by_assignee = {}
    unassigned = []
    for item in all_delegation:
        assignee = item["task"].assignee
        if assignee:
            by_assignee.setdefault(assignee, []).append(item)
        else:
            unassigned.append(item)

    # 담당자별 현황
    lines.append("")
    lines.append("┌────────────────────────────────────────────────────┐")
    lines.append("│  담당자별 위임 현황                                 │")
    lines.append("├──────────┬───────┬───────┬──────────────────────────┤")
    lines.append("│ 담당자   │ 완료  │ 미확인│ 역할                     │")
    lines.append("├──────────┼───────┼───────┼──────────────────────────┤")

    for assignee in KNOWN_ASSIGNEES:
        items = by_assignee.get(assignee, [])
        if not items:
            continue
        done = sum(1 for i in items if i["task"].done)
        pending = len(items) - done
        role = KNOWN_ASSIGNEES.get(assignee, "")
        status_icon = "✅" if pending == 0 else "⚠️"
        lines.append(
            f"│ {status_icon} {assignee:<5} │ {done:<5} │ {pending:<5} │ {role:<24} │"
        )

    # 등록되지 않은 담당자 처리
    for assignee, items in by_assignee.items():
        if assignee not in KNOWN_ASSIGNEES:
            done = sum(1 for i in items if i["task"].done)
            pending = len(items) - done
            status_icon = "✅" if pending == 0 else "⚠️"
            lines.append(
                f"│ {status_icon} {assignee:<5} │ {done:<5} │ {pending:<5} │ {'(미등록)':<24} │"
            )

    lines.append("└──────────┴───────┴───────┴──────────────────────────┘")

    # 미확인 상세 내역
    pending_items = [i for i in all_delegation if not i["task"].done]
    if pending_items:
        lines.append("")
        lines.append("⚠️  확인 필요 항목 (미완료)")
        lines.append("─" * 56)
        for item in pending_items:
            task = item["task"]
            assignee_str = f"[{task.assignee}]" if task.assignee else "[미지정]"
            deadline_str = ""
            if task.deadline:
                deadline_str = f" ⏰ ~{task.deadline}"
            lines.append(
                f"  {item['date']}-{item['dow']} │ {assignee_str} {task.content}{deadline_str}"
            )

    # 마감 임박/초과 건 별도 표시
    deadline_items = [
        i for i in pending_items if i["task"].deadline
    ]
    if deadline_items:
        lines.append("")
        lines.append("🔴 마감일 있는 미완료 건")
        lines.append("─" * 56)
        for item in deadline_items:
            task = item["task"]
            lines.append(
                f"  [{task.assignee}] {task.content} → 마감: {task.deadline}"
            )

    # 완료된 위임 건 (확인 완료)
    done_items = [i for i in all_delegation if i["task"].done]
    if done_items:
        lines.append("")
        lines.append("✅ 완료 확인된 위임 건")
        lines.append("─" * 56)
        for item in done_items:
            task = item["task"]
            assignee_str = f"[{task.assignee}]" if task.assignee else ""
            lines.append(
                f"  {item['date']}-{item['dow']} │ {assignee_str} {task.content}"
            )

    # 금요일 체크리스트
    lines.append("")
    lines.append("=" * 56)
    lines.append("📋 금요일 위임 결과 확인 체크리스트")
    lines.append("=" * 56)
    for item in pending_items:
        task = item["task"]
        assignee_str = f"{task.assignee}" if task.assignee else "미지정"
        lines.append(f"  □ {assignee_str}에게 확인: {task.content}")

    lines.append("")
    lines.append("─" * 56)
    lines.append(f"총 위임: {len(all_delegation)}건 │ "
                 f"완료: {len(done_items)}건 │ "
                 f"미확인: {len(pending_items)}건")

    return "\n".join(lines)


def save_report(report: str, filename: str = None):
    """리포트를 reports/ 폴더에 저장"""
    reports_dir = os.path.join(os.path.dirname(__file__), "..", "reports")
    os.makedirs(reports_dir, exist_ok=True)
    if filename is None:
        filename = f"delegation-{TODAY}.md"
    filepath = os.path.join(reports_dir, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(report)
    return filepath


if __name__ == "__main__":
    notes = load_week_notes()
    if not notes:
        print("❌ obsidian-sync/ 폴더에 .md 파일이 없습니다.")
        sys.exit(1)

    report = generate_delegation_report(notes)
    print(report)

    filepath = save_report(report)
    print(f"\n💾 리포트 저장: {filepath}")
