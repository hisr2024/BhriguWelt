"""Shared karmic journey: each link checked on hand-built charts."""
import os
import sys
from datetime import datetime, timezone

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

E = pytest.importorskip("services.ephemeris_core")
if not E.SWISSEPH_AVAILABLE:  # pragma: no cover
    pytest.skip("pyswisseph not installed", allow_module_level=True)

from services import karmic_bond as K  # noqa: E402
from app import app as flask_app  # noqa: E402

NOW = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)


def dms(sign, deg):
    return sign * 30 + deg


def chart(lons, asc_sign, asc_deg=15.0, born=datetime(1990, 5, 15, 5, tzinfo=timezone.utc)):
    return {'planets': {p: {'longitude': v, 'speed': 1.0} for p, v in lons.items()},
            'ascendant': {'sign': E.SIGNS[asc_sign], 'degree': asc_sign * 30 + asc_deg},
            'birth_details': {'utc': born.isoformat()}}


# A: Cancer rising. 9th house Pisces, Sun in Taurus.
A = {'Sun': dms(1, 10), 'Moon': dms(8, 20), 'Mars': dms(10, 5), 'Mercury': dms(0, 12), 'Jupiter': dms(2, 15),
     'Venus': dms(11, 18), 'Saturn': dms(9, 2), 'Rahu': dms(9, 17), 'Ketu': dms(3, 17)}
# B: Moon in Pisces (A's 9th), Lagna Capricorn, Sun in Leo.
B = {'Sun': dms(4, 3), 'Moon': dms(11, 8), 'Mars': dms(6, 22), 'Mercury': dms(4, 20), 'Jupiter': dms(7, 11),
     'Venus': dms(5, 1), 'Saturn': dms(10, 25), 'Rahu': dms(3, 2), 'Ketu': dms(9, 2)}


def run(relation='father', a=A, b=B, a_asc=3, b_asc=9, **kw):
    return K.compare(chart(a, a_asc), chart(b, b_asc), relation, 'Asha', 'Ravi', now=NOW, **kw)


def kinds(r):
    return {l['kind'] for l in r['links']}


def test_relation_place_is_found_in_the_right_house():
    r = run('father')
    fit = [l for l in r['links'] if l['kind'] == 'relation']
    assert fit and "Ravi's Moon (Pisces) falls in Asha's 9th house, the house of the father" in fit[0]['astro']
    assert not [l for l in run('mother')['links'] if 'house of the mother' in l['astro']]   # 4th is Libra


def test_significator_of_the_relation():
    # A's Sun (father) in Taurus; put B's Lagna there.
    r = run('father', b_asc=1)
    assert any("sign of Asha's Sun, significator of the father" in l['astro'] for l in r['links'])


def test_node_and_saturn_contacts_are_said_once_when_mutual():
    r = run('other')
    nodes = [l for l in r['links'] if l['kind'] == 'nodes']
    # A's Rahu in Capricorn on B's Lagna; B's Rahu in Cancer on A's Lagna: one Rahu bond, both placements.
    rahu = [l for l in nodes if 'Rahu' in l['astro']]
    assert len(rahu) == 1 and rahu[0].get('mutual') and rahu[0]['simple'].startswith('Between Asha and Ravi')
    sat = [l for l in r['links'] if l['kind'] == 'saturn']
    assert any("Asha's Saturn is in Capricorn on Ravi's Lagna" in l['astro'] for l in sat)


def test_house_overlay_and_tara_both_ways():
    r = run('other')
    houses = [l for l in r['links'] if l['kind'] == 'houses']
    assert any("Ravi's Moon (Pisces) falls in Asha's 9th house" in l['astro'] for l in houses)
    stars = [l['astro'] for l in r['links'] if l['kind'] == 'stars']
    sa, sb = int(A['Moon'] / E.NAK_SPAN), int(B['Moon'] / E.NAK_SPAN)
    assert any(K.TARA[(sb - sa) % 27 % 9] in s for s in stars) and any(K.TARA[(sa - sb) % 27 % 9] in s for s in stars)


def test_no_birth_time_drops_house_and_lagna_links():
    r = run('father', timed_a=False, timed_b=False)
    assert 'relation' not in {l['kind'] for l in r['links'] if 'house' in l['astro']}
    assert 'houses' not in kinds(r)
    assert not any('Lagna' in l['astro'] for l in r['links'])


def test_summary_and_wording():
    r = run('father')
    assert r['depth'] in ('deep', 'marked', 'light') and r['summary'].startswith('A ')
    jargon = ('Rahu', 'Ketu', 'Saturn', 'Jupiter', 'house', 'Lagna', 'tara', 'Atmakaraka', 'mahadasha')
    assert not any(w in l['simple'] for l in r['links'] for w in jargon)
    prompt = K.reading_prompt(r, 'Asha', 'Ravi')
    assert "Ravi is Asha's father" in prompt and 'Do not name planets' in prompt


def test_unknown_relation_falls_back():
    assert run('neighbour')['relation'] == 'other'


@pytest.fixture
def client():
    flask_app.config['TESTING'] = True
    with flask_app.test_client() as c:
        with flask_app.app_context():
            from models import db
            db.create_all()
            yield c


def test_endpoint_returns_links_without_spending_ai(client, monkeypatch):
    called = []
    monkeypatch.setattr('services.openai_service.OpenAIService.generate_prediction',
                        lambda *a, **k: called.append(1) or 'reading', raising=False)
    body = {'relation': 'mother', 'reading': False,
            'person1': {'name': 'Asha', 'date_of_birth': '1990-05-15', 'time_of_birth': '10:30', 'place_of_birth': 'New Delhi',
                        'latitude': 28.61, 'longitude': 77.2, 'timezone': 'Asia/Kolkata'},
            'person2': {'name': 'Mira', 'date_of_birth': '1965-08-02', 'time_of_birth': '', 'place_of_birth': 'Mumbai',
                        'latitude': 19.07, 'longitude': 72.87, 'timezone': 'Asia/Kolkata'}}
    res = client.post('/api/matchmaking/karmic-bond', json=body)
    data = res.get_json()
    assert res.status_code == 200 and data['status'] == 'success' and data['links'] and data['reading'] is None
    assert data['relation_label'] == 'mother' and data['birth_time_used'] == {'a': True, 'b': False}
    assert not called
    assert client.post('/api/matchmaking/karmic-bond', json={**body, 'relation': 'boss'}).status_code == 400
