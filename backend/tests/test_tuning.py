from pathlib import Path

from app.tuning import (
    BASELINE_TEXT_MODEL,
    COMPARISON_TEXT_MODEL,
    is_reasoning_model,
    text_profiles_for,
)


def test_reasoning_and_4o_mini_profiles_match_supported_parameters():
    assert BASELINE_TEXT_MODEL == 'gpt-6.1-terra'
    assert COMPARISON_TEXT_MODEL == 'gpt-4o-mini'
    assert is_reasoning_model('gpt-6.1-terra') is True
    assert is_reasoning_model('gpt-4o-mini') is False

    baseline = text_profiles_for(BASELINE_TEXT_MODEL)
    assert baseline['chat']['model'] == 'gpt-6.1-terra'
    assert baseline['chat']['reasoning'] == {'effort': 'low'}
    assert baseline['chat']['text'] == {'verbosity': 'low'}
    assert baseline['summary']['reasoning'] == {'effort': 'low'}
    assert baseline['art']['reasoning'] == {'effort': 'low'}

    mini = text_profiles_for('gpt-4o-mini')
    for key in ('chat', 'summary', 'art'):
        assert mini[key]['model'] == 'gpt-4o-mini'
        assert 'reasoning' not in mini[key]
        assert 'text' not in mini[key]
        assert 'max_output_tokens' in mini[key]


def test_baseline_model_backup_exists():
    backup_dir = Path(__file__).resolve().parents[1] / 'backups' / 'baseline_gpt_6_1_terra'
    assert (backup_dir / 'tuning.py').is_file()
    assert (backup_dir / '.env.example').is_file()
    assert "TEXT_MODEL = os.getenv('TEXT_MODEL', 'gpt-6.1-terra')" in (backup_dir / 'tuning.py').read_text(encoding='utf-8')
