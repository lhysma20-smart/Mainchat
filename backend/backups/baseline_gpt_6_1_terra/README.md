# 기존 모델 설정 백업 (`gpt-6.1-terra`)

`gpt-4o-mini` 비교 테스트를 위해 변경하기 전의 원본 모델 설정 백업입니다.

## 포함된 파일
- `tuning.py`: `TEXT_MODEL = 'gpt-6.1-terra'`, `reasoning={'effort': 'low'}`, `text={'verbosity': 'low'}` 포함 원본 설정
- `.env.example`: 원본 환경변수 예제

## 빠른 비교 전환 방법 (코드 복원 없이 전환 가능)
`backend/app/tuning.py`의 `text_profiles_for(model)`이 모델 계열에 맞춰 인자를 자동 구성하므로, `backend/.env`에서 `TEXT_MODEL` 값만 바꿔서 서버·작업자를 재시작하면 두 모델을 바로 비교할 수 있습니다.

- `gpt-4o-mini` 테스트:
  `TEXT_MODEL=gpt-4o-mini`
- 기존 `gpt-6.1-terra` 복귀:
  `TEXT_MODEL=gpt-6.1-terra`

앱 설정 화면의 **최근 AI 호출 측정값 보기**(`/metrics`)에서 각 호출의 `model`, `settings`, 응답 시간(`seconds`), 첫 토큰 시간(`first_token_seconds`), 토큰 사용량(`usage`)을 나란히 비교할 수 있습니다.

## 완전 복원이 필요한 경우
`backend/backups/baseline_gpt_6_1_terra/tuning.py`를 `backend/app/tuning.py`로 복사한 뒤 API 서버와 작업자를 재시작하세요.
