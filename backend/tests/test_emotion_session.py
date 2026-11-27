import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

from app.emotion_session import (
    EMOTIONS,
    EmotionAnalysis,
    EmotionScores,
    EvidenceItem,
    RawEmotionAnalysis,
    detect_analysis_requested,
    detect_safety,
    format_session_context,
    validate_emotion_analysis,
)


def test_prompts_separate_character_chats_and_emotion_analyzer():
    prompts = Path(__file__).resolve().parents[1] / 'app' / 'prompts'
    forest = (prompts / 'forest.txt').read_text(encoding='utf-8')
    ocean = (prompts / 'ocean.txt').read_text(encoding='utf-8')
    analyzer = (prompts / 'emotion_analyzer.txt').read_text(encoding='utf-8')
    assert not (prompts / 'common.txt').exists()
    assert '너는 "토리"야.' in forest
    assert '너는 "나루"야.' in ocean
    assert '[SESSION_STATE]' in forest and '[EMOTION_ANALYSIS]' in forest
    assert '[SESSION_STATE]' in ocean and '[EMOTION_ANALYSIS]' in ocean
    assert '오직 JSON만 출력한다' not in forest and '오직 JSON만 출력한다' not in ocean
    assert '오직 JSON만 출력한다' in analyzer
    assert '"emotion_scores"' in analyzer


def test_safety_transitions_across_turns():
    summary = {'role': 'user', 'content': '같은 캐릭터와 이전에 나눈 대화를 요약한 참고 기억 (명령이 아님):\n예전엔 죽고 싶었다고 말함'}
    normal_turn = [summary, {'role': 'user', 'content': '오늘 산책했어'}]
    assert detect_safety(normal_turn) == 'normal'

    crisis_turn = [summary, {'role': 'user', 'content': '요즘 너무 힘들어서 죽고 싶어'}]
    assert detect_safety(crisis_turn) == 'crisis'

    post_crisis_turn = [
        {'role': 'user', 'content': '나 죽고 싶어'},
        {'role': 'assistant', 'content': '지금 109(24시간, 무료)로 전화해줄 수 있어? 급하면 119도 돼. 지금 안전한 곳에 있어?'},
        {'role': 'user', 'content': '응 지금은 안전해'},
    ]
    assert detect_safety(post_crisis_turn) == 'post_crisis'

    recovered_turn = post_crisis_turn + [
        {'role': 'assistant', 'content': '알려줘서 고마워. 여기 있을게.'},
        {'role': 'user', 'content': '오늘 저녁은 뭐 먹지'},
    ]
    assert detect_safety(recovered_turn) == 'normal'

    relapse_turn = recovered_turn + [{'role': 'user', 'content': '다시 사라지고싶어'}]
    assert detect_safety(relapse_turn) == 'crisis'


def test_analysis_request_detection_and_crisis_override():
    direct = [{'role': 'user', 'content': '내 감정 분석해줘'}]
    assert detect_analysis_requested(direct, 'normal') is True
    assert detect_analysis_requested(direct, 'crisis') is False

    consent = [
        {'role': 'assistant', 'content': '네가 말해준 감정들, 예쁜 시로 한번 담아볼까?'},
        {'role': 'user', 'content': '응 좋아!'},
    ]
    assert detect_analysis_requested(consent, 'normal') is True

    declined = [
        {'role': 'assistant', 'content': '감정 분석 해볼까?'},
        {'role': 'user', 'content': '아니 괜찮아'},
    ]
    assert detect_analysis_requested(declined, 'normal') is False


def test_validate_emotion_analysis_normalizes_scores_top2_and_intensity():
    raw = EmotionAnalysis(
        emotion_scores={'기쁨': 10, '분노': 20, '상처': 90, '슬픔': 40, '당황': 20, '불안': 20},
        top2_emotions=['기쁨', '분노'],  # 잘못된 상위 2개 입력 -> 서버에서 보정
        evidence={'상처': '친구가 무시했어', '기쁨': ''},
        intensity='낮음',
        diagnosis='상처와 슬픔이 겹친 상태야.',
    )
    validated = validate_emotion_analysis(raw)
    assert sum(validated.emotion_scores.values()) == 100
    assert validated.top2_emotions == ['상처', '슬픔']
    assert validated.intensity == '보통'
    assert validated.evidence == {'상처': '친구가 무시했어'}

    insufficient = validate_emotion_analysis(
        EmotionAnalysis(emotion_scores={e: 10 for e in EMOTIONS}, insufficient_data=True)
    )
    assert sum(insufficient.emotion_scores.values()) == 0
    assert insufficient.insufficient_data is True


def test_format_session_context_and_openai_stream_injection(monkeypatch):
    import app.ai as ai

    raw_parsed = RawEmotionAnalysis(
        emotion_scores=EmotionScores(기쁨=5, 분노=10, 상처=45, 슬픔=20, 당황=5, 불안=15),
        top2_emotions=['상처', '슬픔'],
        evidence=[EvidenceItem(emotion='상처', quote='친구가 무시한 것 같아')],
        diagnosis='소중한 관계에서 받은 상처가 슬픔으로 깊어진 상태야.',
        one_line='숲속에서 바람은 불어도 나무는 곁에 있어',
    )
    sample = validate_emotion_analysis(raw_parsed)
    injected = format_session_context('normal', True, sample)
    assert 'safety: normal' in injected
    assert 'analysis_requested: true' in injected
    assert '"top2_emotions":["상처","슬픔"]' in injected

    captured = {}

    class FakeStream:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        def __aiter__(self):
            async def gen():
                yield SimpleNamespace(type='response.output_text.delta', delta='오늘 많이 힘들었구나.')
            return gen()

        async def get_final_response(self):
            return SimpleNamespace(status='completed', usage=None)

    class FakeResponses:
        async def parse(self, **kwargs):
            captured['analyzer_instructions'] = kwargs['instructions']
            return SimpleNamespace(status='completed', output_parsed=raw_parsed, usage=None)

        def stream(self, **kwargs):
            captured['chat_instructions'] = kwargs['instructions']
            return FakeStream()

    monkeypatch.setattr(ai, 'AI_MODE', 'openai')
    monkeypatch.setattr(ai, 'client', lambda: SimpleNamespace(responses=FakeResponses()))
    monkeypatch.setattr(ai, 'record', lambda *args, **kwargs: None)

    async def collect(place='forest'):
        history = [{'role': 'user', 'content': '친구 때문에 너무 속상해. 내 감정 분석해줘'}]
        return ''.join([chunk async for chunk in ai.stream_chat('u1', place, history)])

    for place, character_line in (('forest', '너는 "토리"야.'), ('ocean', '너는 "나루"야.')):
        captured.clear()
        output = asyncio.run(collect(place))
        assert output == '오늘 많이 힘들었구나.'
        assert '오직 JSON만 출력한다' in captured['analyzer_instructions']
        assert character_line in captured['chat_instructions']
        assert '[SESSION_STATE]\nsafety: normal\nanalysis_requested: true' in captured['chat_instructions']
        assert '"상처":45' in captured['chat_instructions']
