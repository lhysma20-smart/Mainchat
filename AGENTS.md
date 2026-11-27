# 마음이 머무는 곳 — 프로젝트 작업 지침

## 목표
Maintain the React Native + Expo + TypeScript mobile app and FastAPI backend. Forest (squirrel Tori) and ocean (seagull Naru) are the two AI chat spaces. The separate counseling tab routes users to an actual one-to-one professional counselor.

## 구현 원칙
- 모바일 코드는 `mobile/`, 서버 코드는 `backend/`에서 관리한다. WebView로 앱을 만들지 않는다.
Keep forest and ocean as the only AI chat spaces. Counseling shows three flower images and counselor names, then lets a member choose a gallery artwork as their profile and request a session with the mapped professional account. Do not add AI counselor prompts or user-selectable counselor roles. Preserve existing counseling records.
- 앱에서 참조하는 이미지는 `mobile/assets/`에서 정적 `require`로 불러온다. 앱 아이콘, 공통 효과 이미지, 예시 그림은 실제 사용 여부를 확인한 뒤 정리한다.
- mock 모드도 외부 API 없이 실행 가능해야 한다. 미구현 기능과 시연 동작은 화면에서 구분한다.
- OpenAI 키와 사용자 데이터는 출력·커밋하지 않는다. API 키는 `backend/.env`에만 둔다.
- 테스트는 사용자 데이터와 실제 키를 사용하지 않는다. 기본 안전 설정을 유지한다.

## 변경 완료 조건
- Expo/React Native API를 변경할 때 `mobile/package.json`의 SDK 버전을 확인하고 같은 SDK의 공식 문서를 확인한다.
- 코드 변경 후 관련 타입 검사와 린트를 실행하고 결과를 보고한다. 테스트를 변경했으면 관련 테스트도 실행한다.
- 검증하지 않은 기기·배포 환경은 완료로 표현하지 않는다. 구현 범위와 남은 검증 항목을 `docs/PROGRESS.md`에 기록한다.
