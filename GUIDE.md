# 따능스쿨 Claude Code 자동화 가이드

## 폴더 구조

```
voc/
├── obsidian-sync/     ← 옵시디언 daily note를 여기에 복사
├── scripts/           ← 자동화 스크립트
│   ├── obsidian_parser.py      (기반 파서)
│   ├── delegation_tracker.py   (위임 추적기)
│   ├── curriculum_feedback.py  (커리큘럼 피드백)
│   ├── qa_draft.py             (Q&A 초안 생성)
│   ├── mission_tracker.py      (미션 정산)
│   └── weekly_review.py        (주간 회고)
├── data/
│   └── faq.json       ← Q&A 답변 데이터베이스
├── reports/           ← 자동 생성된 리포트 저장
└── templates/         ← 옵시디언 노트 템플릿
```

---

## 사용법

### 0. 옵시디언 연동 (매주 금요일)

옵시디언에서 이번 주 daily note(.md)를 `obsidian-sync/` 폴더에 복사합니다.

```
# 예시: 옵시디언 Vault에서 복사
cp ~/옵시디언/따능스쿨/260217-월.md  obsidian-sync/
cp ~/옵시디언/따능스쿨/260218-화.md  obsidian-sync/
...
```

기존 파일은 덮어써도 됩니다. 새 주가 시작되면 이전 주 파일을 삭제하거나 그대로 두면 됩니다.

---

### 1. 위임 업무 추적 (금요일 퇴근 전)

```bash
python3 scripts/delegation_tracker.py
```

**출력 내용:**
- 담당자별(영광/지놀/처형) 완료/미확인 현황 테이블
- 마감일 임박 건 알림
- 금요일 확인 체크리스트

**활용:** 금요일에 실행 → 체크리스트 보고 영광/지놀/처형에게 확인 연락

---

### 2. 강사 커리큘럼 피드백 (강사가 커리큘럼 제출 시)

```bash
# 실제 커리큘럼 파일
python3 scripts/curriculum_feedback.py 퀸리_커리큘럼.md 퀸리

# 샘플 테스트
python3 scripts/curriculum_feedback.py --sample
```

**출력 내용:**
- 13개 체크리스트 항목 자동 점검 (구조/목표/실습/수익화/표준)
- 100점 만점 점수 + 등급 (우수/양호/보통/미흡)
- 구체적 개선 제안

**활용:** 강사가 커리큘럼 보내면 → 이 스크립트로 1차 분석 → 결과 보고 대표님이 최종 피드백

---

### 3. Q&A 답변 초안 (매일 점심 카톡/와디즈 답변 시)

```bash
# 키워드로 검색
python3 scripts/qa_draft.py "환불 취소"
python3 scripts/qa_draft.py "크레딧 충전"
python3 scripts/qa_draft.py "강의 언제 시작"

# 전체 FAQ 목록 보기
python3 scripts/qa_draft.py --list

# FAQ 추가 가이드
python3 scripts/qa_draft.py --add
```

**출력 내용:**
- 매칭되는 답변 후보 1~3개 (복사해서 바로 붙여넣기 가능)
- 따능이 대표님 말투로 작성됨

**FAQ 추가:** `data/faq.json` 파일에 직접 추가하거나, Claude Code에 "faq.json에 새 질문 추가해줘"라고 요청

---

### 4. 수강생 미션 정산 (매주 강의 후)

```bash
# CSV 파일로
python3 scripts/mission_tracker.py 미션현황.csv "9기 4주차"

# 샘플 테스트
python3 scripts/mission_tracker.py --sample
```

**CSV 형식:**
```
이름,패키지,1주차,2주차,3주차,4주차,후기
홍길동,챌린저,O,O,O,X,O
```

**출력 내용:**
- 패키지별(전문가/챌린저/스타터) 포인트·크레딧 자동 계산
- 미완료자 → 독려 대상
- 전문가 전환 유도 대상 (챌린저 중 완료율 75%+)
- 후기 미작성자 → 보너스 안내 대상

---

### 5. 주간 회고 (금요일 저녁)

```bash
python3 scripts/weekly_review.py
```

**출력 내용:**
- 전체 완료율 + 프로그레스바
- 일별 완료율 비교
- 카테고리별 업무 분석 (와디즈/홍보/강의/강사/따능AI/AIAC/재무/운영)
- 위임 현황 종합
- 미완료 이월 목록
- **다음 주 TOP 3 자동 추천**
- 저녁 시간 배분 제안

---

## 금요일 루틴 (5분)

```bash
# 1. 옵시디언 daily note 복사 (드래그 or cp)
# 2. 한 번에 실행
python3 scripts/weekly_review.py
python3 scripts/delegation_tracker.py
```

이 두 리포트만 보면 주간 회고 + 위임 확인 + 다음 주 계획이 한 번에 끝납니다.
