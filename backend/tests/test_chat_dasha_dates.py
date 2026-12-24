"""Dates of the running dasha in chat answers always equal the computed ones."""
import pytest

from services.ai_service import AIService
from services.wisdom_core_pipeline import chat_grounding, correct_dasha_dates, remove_false_sentences

FACTS = {
    'lagna': 'Virgo',
    'planets': {
        'Saturn': {'sign': 'Libra', 'house': 2},
        'Mars': {'sign': 'Cancer', 'house': 11},
        'Moon': {'sign': 'Cancer', 'house': 11},
    },
    'dasha': {
        'maha_dasha': 'Moon', 'maha_start': '2019-10-23', 'maha_end': '2029-10-22',
        'antar_dasha': 'Mercury', 'antar_start': '2025-08-22', 'antar_end': '2027-01-22',
    },
}


def test_the_reading_that_gave_24_months():
    text = ("Since your current Vimshottari Dasha is Moon-Mercury (2025-01-23 to 2027-01-22), this "
            "antardasha emphasizes communication.")
    fixed, notes = correct_dasha_dates(text, FACTS)
    assert '(2025-08-22 to 2027-01-22)' in fixed and '2025-01-23' not in fixed
    assert len(notes) == 1


@pytest.mark.parametrize('wrong, right', [
    ('Mercury antardasha runs from January 2025 to January 2027.', 'from August 2025 to January 2027.'),
    ('The Moon–Mercury period, 23 Jan 2025 – 22 Jan 2027, favours study.', '22 August 2025 – 22 January 2027'),
    ('Your Moon mahadasha lasts until May 2030.', 'until October 2029.'),
    ('The Mercury bhukti ends on 1 March 2027.', 'ends on 22 January 2027.'),
])
def test_other_ways_of_writing_it(wrong, right):
    fixed, notes = correct_dasha_dates(wrong, FACTS)
    assert right in fixed and notes


@pytest.mark.parametrize('text', [
    'Moon-Mercury (2025-08-22 to 2027-01-22) favours study.',
    'Mercury antardasha runs from August 2025 to January 2027.',
    'Your Moon mahadasha lasts until October 2029.',
    # Another period, or no period at all: not ours to change.
    'Moon-Ketu follows from January 2027 to August 2027.',
    'Work steadily from January 2027 to March 2027.',
    'The Moon mahadasha began before the Venus antardasha of March 2028 to May 2029.',
])
def test_true_or_unrelated_dates_are_left_alone(text):
    assert correct_dasha_dates(text, FACTS) == (text, [])


def test_headings_and_line_breaks_survive():
    text = "### Remedies\nKeep steady. Saturn in the 7th house delays.\n\nActionable Next Steps\n- Write daily.\n- Rest."
    cleaned, removed = remove_false_sentences(text, FACTS)
    assert removed and '7th house' not in cleaned
    assert cleaned == "### Remedies\nKeep steady.\n\nActionable Next Steps\n- Write daily.\n- Rest."


def test_the_question_prompt_carries_the_chart_and_no_made_up_sources():
    grounding = chat_grounding(FACTS)
    assert '2025-08-22 → 2027-01-22' in grounding
    assert 'Saturn exalted' in grounding and 'Mars debilitated' in grounding
    assert '10th Mercury (Gemini)' in grounding

    service = AIService.__new__(AIService)

    class Wisdom:
        def get_ai_chat_context(self, message, data):
            return {'system_prompt': 'x' * 200 + '\n**Sources:** Bhrigu Samhita - Saturn principles'}

    service.core_wisdom = Wisdom()
    prompt = service._build_chat_prompt('How will my app do?', {'verified_chart': grounding}, [])
    assert grounding in prompt
    assert '**Sources:**' not in prompt
