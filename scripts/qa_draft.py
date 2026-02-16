#!/usr/bin/env python3
"""
[스크립트 3] Q&A 초안 생성기
- FAQ 데이터베이스에서 질문 유형별 답변 초안 자동 생성
- 와디즈 댓글, 카톡 개인톡, 메일 질문에 대한 템플릿 답변
- 키워드 매칭으로 가장 적합한 답변 후보 제시

사용법:
  python3 qa_draft.py "챌린저랑 전문가 차이"
  python3 qa_draft.py --list  (전체 FAQ 목록)
  python3 qa_draft.py --add   (새 FAQ 추가 가이드)
"""

import sys
import os
import json
import re
from datetime import datetime

TODAY = datetime.now().strftime("%y%m%d")
FAQ_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "faq.json")

# 기본 FAQ 데이터베이스 (따능스쿨 실제 질의 기반)
DEFAULT_FAQ = [
    {
        "id": 1,
        "category": "와디즈",
        "keywords": ["챌린저", "전문가", "차이", "패키지", "어떤게"],
        "question": "챌린저랑 전문가 패키지 차이가 뭔가요?",
        "answer": """안녕하세요! 따능스쿨 따능이입니다 :)

챌린저 패키지는 AI 아트 기초~중급 과정으로, 이미지와 영상 제작에 집중합니다.

전문가 패키지는 여기에 더해서:
- 수익화 전략 (아마존 KDP, 포트폴리오, 외주)
- 따능AI 크레딧 2배 지원
- 1:1 피드백 포함
- 전문가 전용 보너스 미션

AI 아트를 처음 시작하신다면 챌린저로,
이미 기초가 있고 수익화까지 원하시면 전문가를 추천드립니다!"""
    },
    {
        "id": 2,
        "category": "와디즈",
        "keywords": ["환불", "취소", "반품", "돌려"],
        "question": "환불이 가능한가요?",
        "answer": """안녕하세요! 따능스쿨 따능이입니다.

와디즈 펀딩 특성상 리워드 발송 전까지는 펀딩 취소가 가능합니다.
펀딩 취소를 원하시면 와디즈 앱/웹에서 직접 취소하실 수 있습니다.

다만, 이미 리워드(강의 접근권)가 발송된 후에는
와디즈 정책에 따라 취소가 어려울 수 있습니다.

혹시 강의 내용이 기대와 다르신 부분이 있으시면
구체적으로 말씀해주시면 도움 드리겠습니다!"""
    },
    {
        "id": 3,
        "category": "와디즈",
        "keywords": ["강의", "언제", "시작", "일정", "날짜", "라이브"],
        "question": "강의는 언제 시작하나요?",
        "answer": """안녕하세요! 따능스쿨 따능이입니다 :)

라이브 강의는 매주 화요일 저녁에 진행됩니다.
정확한 시작일은 펀딩 종료 후 안내드리며,
보통 펀딩 종료 1~2주 후에 시작합니다.

라이브에 참석하지 못하셔도 녹화본을 제공하니
부담 없이 참여하실 수 있습니다!"""
    },
    {
        "id": 4,
        "category": "카톡",
        "keywords": ["크레딧", "따능AI", "충전", "소진", "부족"],
        "question": "따능AI 크레딧이 부족해요 / 추가 충전하고 싶어요",
        "answer": """안녕하세요! 따능이입니다 :)

따능AI 크레딧은 매월 자동 충전됩니다.
추가 크레딧이 필요하시면 따능AI 사이트에서
직접 구매하실 수 있습니다.

혹시 미션 수행 중 크레딧이 부족하시면
미션 인증과 함께 말씀해주시면
보너스 크레딧을 지원해드리겠습니다!"""
    },
    {
        "id": 5,
        "category": "카톡",
        "keywords": ["미션", "과제", "어떻게", "제출", "인증"],
        "question": "미션은 어떻게 제출하나요?",
        "answer": """안녕하세요! 따능이입니다 :)

미션 제출은 카카오톡 오픈채팅방에서 진행합니다.

1. 미션 내용에 맞춰 작품을 제작합니다
2. 오픈채팅방에 작품 이미지와 간단한 후기를 올립니다
3. 운영매니저가 확인 후 포인트를 지급합니다

미션 완료 시 포인트와 따능AI 크레딧을 드리니
꼭 참여해주세요!"""
    },
    {
        "id": 6,
        "category": "메일",
        "keywords": ["세금계산서", "현금영수증", "영수증", "증빙"],
        "question": "세금계산서 / 현금영수증 발행이 가능한가요?",
        "answer": """안녕하세요! 따능스쿨 따능이입니다.

세금계산서 및 현금영수증 발행 가능합니다.

필요하신 경우 아래 정보를 회신해주시면
발행 처리해드리겠습니다.

[세금계산서]
- 사업자등록번호:
- 상호:
- 대표자명:
- 이메일:

[현금영수증]
- 휴대폰 번호 또는 사업자등록번호:

감사합니다!"""
    },
    {
        "id": 7,
        "category": "카톡",
        "keywords": ["수강", "기간", "얼마나", "수강기간", "VOD", "녹화"],
        "question": "수강 기간은 얼마나 되나요? 녹화본은 계속 볼 수 있나요?",
        "answer": """안녕하세요! 따능이입니다 :)

라이브 강의는 총 8주간 진행되며,
모든 강의의 녹화본(VOD)은 수강 기간 종료 후에도
계속 시청하실 수 있습니다.

복습이 필요하실 때 언제든 돌려보실 수 있으니
안심하고 수강하시면 됩니다!"""
    },
    {
        "id": 8,
        "category": "와디즈",
        "keywords": ["전자책", "리워드", "ebook", "pdf", "교재"],
        "question": "전자책 리워드는 어떻게 받나요?",
        "answer": """안녕하세요! 따능스쿨 따능이입니다 :)

전자책 리워드는 펀딩 종료 후 이메일로 발송됩니다.
PDF 형식으로 제공되며, 따능AI 활용 가이드와
실전 예제가 포함되어 있습니다.

발송 시 별도로 안내 메일을 드리니
조금만 기다려주세요!"""
    },
]


def init_faq_db():
    """FAQ 데이터베이스 초기화 (없으면 기본값 생성)"""
    os.makedirs(os.path.dirname(FAQ_FILE), exist_ok=True)
    if not os.path.exists(FAQ_FILE):
        with open(FAQ_FILE, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_FAQ, f, ensure_ascii=False, indent=2)
    return load_faq_db()


def load_faq_db() -> list:
    """FAQ 데이터베이스 로드"""
    if not os.path.exists(FAQ_FILE):
        return init_faq_db()
    with open(FAQ_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_faq_db(faq_list: list):
    """FAQ 데이터베이스 저장"""
    os.makedirs(os.path.dirname(FAQ_FILE), exist_ok=True)
    with open(FAQ_FILE, "w", encoding="utf-8") as f:
        json.dump(faq_list, f, ensure_ascii=False, indent=2)


def search_faq(query: str, top_n: int = 3) -> list:
    """키워드 매칭으로 FAQ 검색"""
    faq_list = load_faq_db()
    query_lower = query.lower()
    query_words = set(re.findall(r"[가-힣a-zA-Z]+", query_lower))

    scored = []
    for faq in faq_list:
        score = 0
        faq_keywords = set(k.lower() for k in faq["keywords"])

        # 키워드 직접 매칭
        for kw in faq_keywords:
            if kw in query_lower:
                score += 3

        # 단어 단위 매칭
        for word in query_words:
            for kw in faq_keywords:
                if word in kw or kw in word:
                    score += 1

        # 질문 텍스트 매칭
        if any(w in faq["question"] for w in query_words):
            score += 2

        if score > 0:
            scored.append((score, faq))

    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:top_n]


def format_answer(query: str, results: list) -> str:
    """검색 결과를 포맷팅"""
    lines = []
    lines.append("=" * 56)
    lines.append(f"  💬 Q&A 초안 생성기")
    lines.append(f"  질문: {query}")
    lines.append("=" * 56)

    if not results:
        lines.append("")
        lines.append("❌ 매칭되는 FAQ가 없습니다.")
        lines.append("")
        lines.append("💡 새 FAQ를 추가하려면:")
        lines.append(f"   python3 qa_draft.py --add")
        return "\n".join(lines)

    for i, (score, faq) in enumerate(results, 1):
        lines.append("")
        lines.append(f"━━━ 후보 {i} (매칭점수: {score}) ━━━")
        lines.append(f"카테고리: {faq['category']}")
        lines.append(f"질문: {faq['question']}")
        lines.append(f"")
        lines.append("📋 답변 초안 (복사해서 사용):")
        lines.append("─" * 40)
        lines.append(faq["answer"])
        lines.append("─" * 40)

    lines.append("")
    lines.append("💡 답변을 수정한 후 붙여넣기하세요.")
    lines.append("   새 FAQ 추가: python3 qa_draft.py --add")

    return "\n".join(lines)


def show_all_faq():
    """전체 FAQ 목록 출력"""
    faq_list = load_faq_db()
    lines = []
    lines.append("=" * 56)
    lines.append(f"  📚 FAQ 데이터베이스 ({len(faq_list)}개)")
    lines.append("=" * 56)

    by_category = {}
    for faq in faq_list:
        by_category.setdefault(faq["category"], []).append(faq)

    for category, faqs in by_category.items():
        lines.append(f"\n▸ {category} ({len(faqs)}개)")
        lines.append("─" * 40)
        for faq in faqs:
            keywords_str = ", ".join(faq["keywords"][:4])
            lines.append(f"  [{faq['id']}] {faq['question']}")
            lines.append(f"      키워드: {keywords_str}")

    return "\n".join(lines)


def add_faq_guide():
    """FAQ 추가 가이드"""
    lines = []
    lines.append("=" * 56)
    lines.append("  ➕ FAQ 추가 가이드")
    lines.append("=" * 56)
    lines.append(f"\n데이터 파일: {FAQ_FILE}")
    lines.append("\nJSON 형식으로 아래 구조를 추가해주세요:")
    lines.append("""
{
  "id": 9,
  "category": "와디즈|카톡|메일",
  "keywords": ["키워드1", "키워드2", "키워드3"],
  "question": "자주 받는 질문",
  "answer": "답변 내용\\n줄바꿈 가능"
}
""")
    lines.append("또는 Claude Code에게 이렇게 요청하세요:")
    lines.append('  "faq.json에 새 질문 추가해줘: [질문내용]"')
    return "\n".join(lines)


if __name__ == "__main__":
    init_faq_db()

    if len(sys.argv) < 2:
        print("사용법:")
        print('  python3 qa_draft.py "질문 키워드"')
        print("  python3 qa_draft.py --list   (전체 FAQ)")
        print("  python3 qa_draft.py --add    (FAQ 추가 가이드)")
        sys.exit(0)

    arg = sys.argv[1]

    if arg == "--list":
        print(show_all_faq())
    elif arg == "--add":
        print(add_faq_guide())
    else:
        query = " ".join(sys.argv[1:])
        results = search_faq(query)
        print(format_answer(query, results))
