#!/usr/bin/env python3
"""
따능스쿨 옵시디언 Daily Note 파서
- 옵시디언 마크다운 파일을 읽어서 구조화된 데이터로 변환
- 모든 자동화 스크립트의 기반 모듈
"""

import re
import os
import glob
from dataclasses import dataclass, field
from typing import Optional
from pathlib import Path

OBSIDIAN_SYNC_DIR = Path(__file__).parent.parent / "obsidian-sync"

# 섹션 식별 패턴
SECTION_PATTERNS = {
    "company": re.compile(r"🪓\s*(회사에서|1차 실행|직접 실행)"),
    "delegation": re.compile(r"🤝\s*위임"),
    "home": re.compile(r"🏠\s*(집에서|PT 운동)"),
    "family": re.compile(r"💝\s*가정"),
    "issue": re.compile(r"📌\s*이슈"),
}

# 체크박스 패턴
TASK_DONE = re.compile(r"^\s*-\s*\[x\]\s*(.*)")
TASK_TODO = re.compile(r"^\s*-\s*\[\s*\]\s*(.*)")

# 위임 담당자 패턴: [영광], [지놀], [지니], [처형] 등
DELEGATE_PATTERN = re.compile(r"\[([가-힣a-zA-Z]+)\]\s*(.*)")

# 시간 블록 패턴: [20:40~22:40]
TIME_BLOCK_PATTERN = re.compile(r"\[(\d{1,2}:\d{2})~(\d{1,2}:\d{2})\]")

# 날짜 패턴: [260213-금] 또는 260213(금)
DATE_PATTERN = re.compile(r"\[?(\d{6})-?([월화수목금토일])\]?")


@dataclass
class Task:
    content: str
    done: bool
    section: str
    assignee: Optional[str] = None
    time_start: Optional[str] = None
    time_end: Optional[str] = None
    deadline: Optional[str] = None


@dataclass
class DailyNote:
    date_code: str  # 예: "260213"
    day_of_week: str  # 예: "금"
    filename: str
    tasks: list = field(default_factory=list)
    issues: list = field(default_factory=list)
    raw_content: str = ""

    @property
    def done_count(self) -> int:
        return sum(1 for t in self.tasks if t.done)

    @property
    def total_count(self) -> int:
        return len(self.tasks)

    @property
    def completion_rate(self) -> float:
        if self.total_count == 0:
            return 0.0
        return self.done_count / self.total_count * 100

    @property
    def delegation_tasks(self) -> list:
        return [t for t in self.tasks if t.section == "delegation"]

    @property
    def undone_tasks(self) -> list:
        return [t for t in self.tasks if not t.done]

    def tasks_by_section(self, section: str) -> list:
        return [t for t in self.tasks if t.section == section]


def parse_daily_note(filepath: str) -> DailyNote:
    """단일 daily note 파일을 파싱하여 DailyNote 객체로 반환"""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    filename = os.path.basename(filepath)

    # 날짜 추출
    date_match = DATE_PATTERN.search(content) or DATE_PATTERN.search(filename)
    date_code = date_match.group(1) if date_match else "000000"
    day_of_week = date_match.group(2) if date_match else "?"

    note = DailyNote(
        date_code=date_code,
        day_of_week=day_of_week,
        filename=filename,
        raw_content=content,
    )

    # 섹션별 파싱
    current_section = "unknown"
    for line in content.split("\n"):
        stripped = line.strip()

        # 섹션 감지
        for sec_name, pattern in SECTION_PATTERNS.items():
            if pattern.search(stripped):
                current_section = sec_name
                break

        # 이슈 섹션 텍스트 수집
        if current_section == "issue" and stripped and not stripped.startswith("📌"):
            note.issues.append(stripped)
            continue

        # 완료된 태스크
        done_match = TASK_DONE.match(stripped)
        if done_match:
            task = _build_task(done_match.group(1), done=True, section=current_section)
            note.tasks.append(task)
            continue

        # 미완료 태스크
        todo_match = TASK_TODO.match(stripped)
        if todo_match:
            task = _build_task(todo_match.group(1), done=False, section=current_section)
            note.tasks.append(task)
            continue

    return note


def _build_task(raw_content: str, done: bool, section: str) -> Task:
    """태스크 텍스트에서 담당자, 시간 블록 등을 추출"""
    task = Task(content=raw_content.strip(), done=done, section=section)

    # 위임 담당자 추출
    delegate_match = DELEGATE_PATTERN.match(raw_content.strip())
    if delegate_match:
        task.assignee = delegate_match.group(1)
        task.content = delegate_match.group(2).strip()

    # 시간 블록 추출
    time_match = TIME_BLOCK_PATTERN.search(raw_content)
    if time_match:
        task.time_start = time_match.group(1)
        task.time_end = time_match.group(2)

    # 마감일 추출 (예: "2/14까지", "2/12까지")
    deadline_match = re.search(r"(\d{1,2}/\d{1,2})까지", raw_content)
    if deadline_match:
        task.deadline = deadline_match.group(1)

    return task


def load_week_notes(directory: str = None) -> list:
    """디렉토리 내 모든 daily note를 파싱하여 날짜순 정렬 후 반환"""
    if directory is None:
        directory = str(OBSIDIAN_SYNC_DIR)

    md_files = glob.glob(os.path.join(directory, "*.md"))
    notes = []
    for f in md_files:
        basename = os.path.basename(f)
        # 템플릿 파일 제외
        if "template" in basename.lower():
            continue
        try:
            note = parse_daily_note(f)
            notes.append(note)
        except Exception as e:
            print(f"  ⚠ 파싱 실패: {basename} - {e}")

    # 날짜순 정렬
    notes.sort(key=lambda n: n.date_code)
    return notes


def get_week_summary(notes: list) -> dict:
    """주간 요약 통계 반환"""
    total_tasks = sum(n.total_count for n in notes)
    done_tasks = sum(n.done_count for n in notes)
    all_delegation = []
    all_issues = []
    all_undone = []

    for note in notes:
        all_delegation.extend(note.delegation_tasks)
        all_issues.extend(note.issues)
        all_undone.extend(
            (note.date_code, note.day_of_week, t)
            for t in note.undone_tasks
        )

    return {
        "days": len(notes),
        "total_tasks": total_tasks,
        "done_tasks": done_tasks,
        "completion_rate": (done_tasks / total_tasks * 100) if total_tasks > 0 else 0,
        "delegation_tasks": all_delegation,
        "issues": all_issues,
        "undone_items": all_undone,
    }


# CLI 테스트용
if __name__ == "__main__":
    notes = load_week_notes()
    if not notes:
        print("❌ obsidian-sync/ 폴더에 .md 파일이 없습니다.")
    else:
        print(f"📅 {len(notes)}일치 노트 로드 완료\n")
        summary = get_week_summary(notes)
        print(f"✅ 완료율: {summary['done_tasks']}/{summary['total_tasks']} "
              f"({summary['completion_rate']:.1f}%)")
        print(f"🤝 위임 건수: {len(summary['delegation_tasks'])}")
        print(f"📌 이슈: {len(summary['issues'])}건")
        print(f"⬜ 미완료: {len(summary['undone_items'])}건")

        print("\n--- 미완료 항목 ---")
        for date_code, dow, task in summary["undone_items"]:
            assignee = f" [{task.assignee}]" if task.assignee else ""
            print(f"  [{date_code}-{dow}]{assignee} {task.content}")
