# 프롬프트 출처

현재 지원하는 대화 지침은 이 디렉터리의 두 캐릭터 파일과 감정 분석기 파일에 보관합니다.

- forest.txt, ocean.txt: 토리와 나루의 적용 지침, 세션 상태/위기/감정 분석·시·리포트 규칙, 대화 예시 전문
- emotion_analyzer.txt: 대화 기반 감정 경향 JSON 분석기 지침
- 예시는 실제 사용자의 과거 기록으로 저장하지 않습니다. 시스템 지침의 예시로만 전달합니다.
- app/ai.py의 공통 안전 지침(SAFETY)을 앞에 추가하고, 매 턴 [SESSION_STATE]와 [EMOTION_ANALYSIS]를 주입합니다.
