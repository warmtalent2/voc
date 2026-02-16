#!/usr/bin/env python3
"""
[스크립트 2] 강사 커리큘럼 피드백 보조
- 강사가 제출한 커리큘럼 문서를 읽어서 체크리스트 기반 분석
- 따능스쿨 표준 커리큘럼 기준과 비교
- 구조화된 피드백 문서 자동 생성

사용법:
  python3 curriculum_feedback.py <커리큘럼파일.md>
  python3 curriculum_feedback.py --sample  (샘플로 테스트)
"""

import sys
import os
import re
from datetime import datetime

TODAY = datetime.now().strftime("%y%m%d")

# 따능스쿨 커리큘럼 표준 체크리스트
CHECKLIST = {
    "structure": {
        "label": "구조 (주차별 구성)",
        "items": [
            ("주차별 구분이 명확한가?", lambda doc: bool(re.search(r"(\d+주차|\d+주|week\s*\d+)", doc, re.I))),
            ("총 4주 이상 구성인가?", lambda doc: len(re.findall(r"(\d+)주차", doc)) >= 4),
            ("난이도 순서가 입문→중급→고급 흐름인가?", lambda doc: any(
                w in doc for w in ["기초", "입문", "기본", "초급"]
            )),
        ],
    },
    "learning_goals": {
        "label": "학습 목표",
        "items": [
            ("주차별 학습 목표가 명시되어 있는가?", lambda doc: any(
                w in doc for w in ["목표", "학습목표", "배울 내용", "학습 내용", "배우게"]
            )),
            ("최종 결과물(포트폴리오)이 정의되어 있는가?", lambda doc: any(
                w in doc for w in ["결과물", "포트폴리오", "최종", "완성", "프로젝트"]
            )),
        ],
    },
    "practice": {
        "label": "실습 & 미션",
        "items": [
            ("실습 과제/미션이 포함되어 있는가?", lambda doc: any(
                w in doc for w in ["미션", "과제", "실습", "챌린지", "연습"]
            )),
            ("따능AI 활용 실습이 포함되어 있는가?", lambda doc: "따능" in doc or "따능AI" in doc),
            ("미션 제출 방식이 안내되어 있는가?", lambda doc: any(
                w in doc for w in ["제출", "업로드", "공유", "인증"]
            )),
        ],
    },
    "monetization": {
        "label": "수익화 연결",
        "items": [
            ("수익화 경로가 언급되어 있는가?", lambda doc: any(
                w in doc for w in ["수익", "판매", "KDP", "아마존", "마켓", "포트폴리오", "의뢰"]
            )),
            ("실제 활용 사례가 포함되어 있는가?", lambda doc: any(
                w in doc for w in ["사례", "후기", "실제", "적용", "활용"]
            )),
        ],
    },
    "ddaneung_standard": {
        "label": "따능스쿨 표준 요소",
        "items": [
            ("AI 도구 명칭이 구체적인가? (미드저니/ChatGPT/따능AI 등)", lambda doc: any(
                w in doc for w in ["미드저니", "Midjourney", "ChatGPT", "GPT", "따능AI",
                                   "클링", "Kling", "런웨이", "Runway", "스테이블"]
            )),
            ("보너스/특전 내용이 있는가?", lambda doc: any(
                w in doc for w in ["보너스", "특전", "혜택", "크레딧", "포인트"]
            )),
            ("커뮤니티 참여 유도가 있는가?", lambda doc: any(
                w in doc for w in ["커뮤니티", "오픈채팅", "디스코드", "AIAC", "클럽"]
            )),
        ],
    },
}


def analyze_curriculum(content: str, instructor_name: str = "미지정") -> str:
    """커리큘럼 문서를 분석하여 피드백 리포트 생성"""
    lines = []
    lines.append("=" * 56)
    lines.append(f"  📝 강사 커리큘럼 피드백 리포트")
    lines.append(f"  강사: {instructor_name}")
    lines.append(f"  분석일: {TODAY}")
    lines.append("=" * 56)

    total_checks = 0
    passed_checks = 0
    issues = []
    strengths = []

    for category_key, category in CHECKLIST.items():
        lines.append(f"\n▸ {category['label']}")
        lines.append("─" * 40)

        for description, check_fn in category["items"]:
            total_checks += 1
            try:
                result = check_fn(content)
            except Exception:
                result = False

            if result:
                passed_checks += 1
                lines.append(f"  ✅ {description}")
                strengths.append(description)
            else:
                lines.append(f"  ❌ {description}")
                issues.append((category["label"], description))

    # 점수 산출
    score = (passed_checks / total_checks * 100) if total_checks > 0 else 0
    grade = _get_grade(score)

    lines.append("")
    lines.append("=" * 56)
    lines.append(f"  종합 점수: {passed_checks}/{total_checks} ({score:.0f}점) — {grade}")
    lines.append("=" * 56)

    # 잘된 점
    if strengths:
        lines.append("")
        lines.append("✅ 잘된 점")
        for s in strengths[:5]:
            lines.append(f"  • {s}")

    # 보완 필요 사항
    if issues:
        lines.append("")
        lines.append("⚠️  보완 필요 사항")
        for category_label, desc in issues:
            lines.append(f"  • [{category_label}] {desc}")

    # 구체적 제안
    lines.append("")
    lines.append("💡 개선 제안")
    lines.append("─" * 56)

    suggestions = _generate_suggestions(issues, content)
    for i, suggestion in enumerate(suggestions, 1):
        lines.append(f"  {i}. {suggestion}")

    # 주차 구조 분석
    weeks = re.findall(r"(\d+)주차", content)
    if weeks:
        lines.append(f"\n📅 감지된 주차: {', '.join(weeks)}주차 (총 {len(weeks)}주)")
    else:
        lines.append("\n📅 주차 구분이 감지되지 않음 → 주차별 구조 추가 권장")

    return "\n".join(lines)


def _get_grade(score: float) -> str:
    if score >= 90:
        return "🏆 우수 — 바로 오픈 가능"
    elif score >= 70:
        return "👍 양호 — 소폭 보완 후 오픈"
    elif score >= 50:
        return "📝 보통 — 주요 항목 보완 필요"
    else:
        return "🔧 미흡 — 전면 재구성 권장"


def _generate_suggestions(issues: list, content: str) -> list:
    suggestions = []

    issue_categories = {cat for cat, _ in issues}

    if "실습 & 미션" in issue_categories:
        suggestions.append(
            "각 주차에 최소 1개의 실습 미션 추가 권장 "
            "(예: '이번 주 배운 내용으로 작품 1점 제작 후 카톡방에 인증')"
        )

    if "수익화 연결" in issue_categories:
        suggestions.append(
            "마지막 주차에 수익화 경로 안내 추가 권장 "
            "(예: 아마존 KDP 출판, 포트폴리오 구성, 외주 플랫폼 등록)"
        )

    if "따능스쿨 표준 요소" in issue_categories:
        suggestions.append(
            "따능AI 크레딧 활용 실습을 50% 이상 포함 권장 "
            "(수강생이 따능AI에 익숙해져야 재구매로 이어짐)"
        )

    if "학습 목표" in issue_categories:
        suggestions.append(
            "각 주차 시작 부분에 '이번 주 학습 후 할 수 있는 것' 1~2줄 추가 권장"
        )

    if "구조 (주차별 구성)" in issue_categories:
        suggestions.append(
            "주차 구분을 명확히 하고, '1주차: 제목', '2주차: 제목' 형식으로 정리 권장"
        )

    if not suggestions:
        suggestions.append("전반적으로 잘 구성되어 있습니다. 세부 내용 확인 후 오픈 가능합니다.")

    return suggestions


def save_report(report: str, instructor_name: str):
    """리포트를 reports/ 폴더에 저장"""
    reports_dir = os.path.join(os.path.dirname(__file__), "..", "reports")
    os.makedirs(reports_dir, exist_ok=True)
    safe_name = re.sub(r"[^\w가-힣]", "_", instructor_name)
    filename = f"curriculum-feedback-{safe_name}-{TODAY}.md"
    filepath = os.path.join(reports_dir, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(report)
    return filepath


# 샘플 커리큘럼 (테스트용)
SAMPLE_CURRICULUM = """
# 퀸리 강사 - AI 아트 실전 과정

## 1주차: AI 아트 입문
- 학습목표: AI 이미지 생성의 기본 원리를 이해하고 첫 작품을 만든다
- 미드저니 기본 사용법
- 프롬프트 작성 기초
- 미션: 프롬프트로 이미지 3장 생성 후 카톡방에 공유

## 2주차: 스타일과 구도
- 다양한 아트 스타일 탐구
- 구도와 색감 조절
- 미션: 특정 스타일로 작품 5점 제작

## 3주차: 따능AI 활용 심화
- 따능AI로 이미지 생성
- 영상 제작 기초 (클링 활용)
- 미션: 따능AI로 숏폼 영상 1개 제작

## 4주차: 포트폴리오 & 수익화
- 결과물: 개인 포트폴리오 완성
- 아마존 KDP 출판 방법
- 수익화 사례 공유
- 커뮤니티 활동 안내 (AIAC 가입)
- 보너스: 따능AI 크레딧 추가 지원
"""


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--sample":
        content = SAMPLE_CURRICULUM
        name = "퀸리 (샘플)"
    elif len(sys.argv) > 1:
        filepath = sys.argv[1]
        name = os.path.splitext(os.path.basename(filepath))[0]
        if len(sys.argv) > 2:
            name = sys.argv[2]
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
    else:
        print("사용법:")
        print("  python3 curriculum_feedback.py <커리큘럼.md> [강사이름]")
        print("  python3 curriculum_feedback.py --sample")
        sys.exit(0)

    report = analyze_curriculum(content, name)
    print(report)

    filepath = save_report(report, name)
    print(f"\n💾 리포트 저장: {filepath}")
