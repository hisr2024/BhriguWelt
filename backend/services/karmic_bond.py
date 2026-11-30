"""
Shared karmic journey of two people: the links between two birth charts.

Each link is computed from the two charts and carries two wordings: ``simple``
(results only, for the Simple view) and ``astro`` (with the placements). The
person reading is "A"; the other person is "B", and ``relation`` says who B
is to A (father, mother, child, sibling, partner, friend, colleague, teacher,
other).

Links, in the order shown:
  relation   B's Moon or Lagna in A's house of that relation, or with A's
             significator of it (BPHS bhava and karaka of each relative)
  nodes      Rahu or Ketu of one on the Sun, Moon or Lagna of the other
  saturn     Saturn of one on, or aspecting, the Moon or Lagna of the other
  soul       Atmakaraka of one on the other's Atmakaraka, Darakaraka or Lagna (Jaimini)
  houses     the house B's Moon falls in from A's Lagna, and the other way round
  stars      tara between the two birth stars (as in Ashtakoot Tara), and a
             shared lord of the birth stars
  jupiter    one's Moon or Sun in trine to the other's Jupiter (Bhrigu Nandi
             Nadi: Jupiter is the jiva)
  periods    both running the same main period now

The comparison is exact; its meaning is tradition. Applying these classical
factors across two charts is a modern synthesis, and each link is labelled so.
Timing is deliberately not predicted (see docs/bhrigu_nadi_rules.md, back-test).
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from services import ephemeris_core as E
from services.ashtakoot import FRIENDS
from services.bhrigu_nadi_rules import SIGNS, Chart, aspects_from, karaka_candidates

RELATIONS: Dict[str, Dict[str, Any]] = {
    # name shown, houses from A's Lagna, significator, the debt or theme
    'father': {'label': 'father', 'houses': (9,), 'karaka': 'Sun', 'theme': 'the debt to father and ancestors'},
    'mother': {'label': 'mother', 'houses': (4,), 'karaka': 'Moon', 'theme': 'the debt to mother and home'},
    'child': {'label': 'child', 'houses': (5,), 'karaka': 'Jupiter', 'theme': 'the merit carried from the past into children'},
    'sibling': {'label': 'brother or sister', 'houses': (3, 11), 'karaka': 'Mars', 'theme': 'the bond of courage and support between siblings'},
    'partner': {'label': 'partner', 'houses': (7,), 'karaka': 'Venus', 'theme': 'the debt and promise of partnership'},
    'friend': {'label': 'friend', 'houses': (11,), 'karaka': None, 'theme': 'friendship and shared wishes'},
    'colleague': {'label': 'colleague', 'houses': (10, 6), 'karaka': 'Saturn', 'theme': 'work and duty done together'},
    'teacher': {'label': 'teacher', 'houses': (9, 5), 'karaka': 'Jupiter', 'theme': 'the debt to teachers'},
    'other': {'label': 'person', 'houses': (), 'karaka': None, 'theme': 'the bond between you'},
}

HOUSE_MEANING = {
    1: ('feels like part of your own self', 'identity'),
    2: ('is tied to family, speech and shared resources', 'family and resources'),
    3: ('brings courage and pushes you to act', 'courage and effort'),
    4: ('feels like home and touches your inner peace', 'home and the heart'),
    5: ('carries merit from the past, and a bond of care or teaching', 'past merit and care'),
    6: ('comes with service, friction or a debt to settle', 'service and debts'),
    7: ('stands opposite you as partner or mirror', 'partnership'),
    8: ('shares hidden things and turns of fate with you', 'shared fate and the hidden'),
    9: ('guides you, as a parent, teacher or source of faith', 'guidance and dharma'),
    10: ('is linked to your work and your place in the world', 'work and duty'),
    11: ('brings support, friends and fulfilled wishes', 'gains and friendship'),
    12: ('asks for giving, letting go or sacrifice', 'giving and release'),
}
KARMIC_HOUSES = {5: 'past merit', 6: 'debt', 8: 'shared fate', 9: 'dharma', 12: 'release'}

TARA = ['Janma', 'Sampat', 'Vipat', 'Kshema', 'Pratyak', 'Sadhaka', 'Vadha', 'Mitra', 'Parama Mitra']
TARA_SIMPLE = {  # what B is for A
    'Janma': ('ease', 'feels alike, almost as if born of the same root'),
    'Sampat': ('ease', 'brings abundance and support'),
    'Vipat': ('lesson', 'can unsettle things; patience is the lesson'),
    'Kshema': ('ease', 'brings safety and well-being'),
    'Pratyak': ('lesson', 'meets resistance that asks for understanding'),
    'Sadhaka': ('ease', 'helps in reaching what is being worked for'),
    'Vadha': ('lesson', 'is a demanding presence that asks for care and boundaries'),
    'Mitra': ('ease', 'is a natural friend'),
    'Parama Mitra': ('ease', 'is a very close friend'),
}


def _link(kind: str, tone: str, weight: float, simple: str, astro: str, provenance: str) -> Dict[str, Any]:
    return {'kind': kind, 'tone': tone, 'weight': round(weight, 2), 'simple': simple, 'astro': astro, 'provenance': provenance}


def _ord(n: int) -> str:
    return f"{n}{'th' if 11 <= n % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _points(c: Chart, timed: bool) -> Dict[str, int]:
    """Sign of the Sun, Moon and (with a birth time) the Lagna."""
    pts = {'Sun': c.sign('Sun'), 'Moon': c.sign('Moon')}
    if timed:
        pts['Lagna'] = E.sign_index(c.asc)
    return pts


def _close(c1: Chart, p: str, c2: Chart, q: str) -> bool:
    lon2 = c2.asc if q == 'Lagna' else c2.lon[q]
    return E.angular_distance(c1.lon[p], lon2) <= 5.0


def _karakas(c: Chart) -> Dict[str, str]:
    cand = karaka_candidates(c)
    if not cand:
        return {}
    order = sorted(cand, key=lambda p: -cand[p])
    return {'ak': order[0], 'dk': order[-1]}


class Person:
    def __init__(self, name: str, chart: Dict[str, Any], timed: bool):
        self.name = name
        self.c = Chart(chart, chart)
        self.timed = timed and self.c.time_accuracy != 'unknown'
        self.pts = _points(self.c, self.timed)


def link_relation(a: Person, b: Person, relation: str) -> List[Dict[str, Any]]:
    rel = RELATIONS.get(relation) or RELATIONS['other']
    out: List[Dict[str, Any]] = []
    if a.timed and rel['houses']:
        house_of = {h: a.c.house_sign(h) for h in rel['houses']}
        hits = [(pt, h) for pt in ('Moon', 'Lagna') if pt in b.pts for h, s in house_of.items() if b.pts[pt] == s]
        if hits:
            pt, h = hits[0]
            out.append(_link('relation', 'bond', 0.9,
                             f"Your chart holds a place for {b.name} as your {rel['label']}: the bond is written into your birth chart, "
                             f"and it carries {rel['theme']}.",
                             f"{b.name}'s {'Moon' if pt == 'Moon' else 'Lagna'} ({SIGNS[b.pts[pt]]}) falls in {a.name}'s {_ord(h)} house, "
                             f"the house of the {rel['label']}.", 'classical bhava, applied across two charts (modern synthesis)'))
    k = rel['karaka']
    if k and k in a.c.lon:
        with_k = [pt for pt in ('Moon', 'Lagna', 'Sun') if pt in b.pts and b.pts[pt] == a.c.sign(k)]
        if with_k:
            out.append(_link('relation', 'bond', 0.8,
                             f"{b.name} stands on the very planet that speaks for your {rel['label']} in your chart, so this "
                             f"bond touches {rel['theme']} directly.",
                             f"{b.name}'s {with_k[0]} is in {SIGNS[a.c.sign(k)]}, the sign of {a.name}'s {k}, significator of the {rel['label']}.",
                             'classical karaka, applied across two charts (modern synthesis)'))
    return out


def link_nodes(x: Person, y: Person, a: Person, b: Person) -> List[Dict[str, Any]]:
    out = []
    for node, tone, simple in (
            ('Ketu', 'ease', 'feels familiar, as if known from before. It comes easily, and it also asks you not to cling'),
            ('Rahu', 'lesson', 'pulls strongly and has something to complete in this life. It is a bond of growth that can feel restless')):
        for pt in ('Moon', 'Sun', 'Lagna'):
            if pt in y.pts and x.c.sign(node) == y.pts[pt]:
                tight = (pt != 'Lagna' or y.c.asc_exact) and _close(x.c, node, y.c, pt)
                out.append(_link('nodes', tone, 0.85 if tight else 0.7,
                                 f"Between {a.name} and {b.name} there is a bond that {simple}.",
                                 f"{x.name}'s {node} is in {SIGNS[y.pts[pt]]} on {y.name}'s {pt}{' (within 5°)' if tight else ''}.",
                                 'modern synthesis (nodes as karmic axis, BPHS; applied across charts)'))
                break
    return out


def link_saturn(x: Person, y: Person) -> List[Dict[str, Any]]:
    s = x.c.sign('Saturn')
    pts = [pt for pt in ('Moon', 'Lagna') if pt in y.pts]
    on = [pt for pt in pts if y.pts[pt] == s]                      # sitting on it outranks an aspect
    seen = [pt for pt in pts if aspects_from('Saturn', s, y.pts[pt])]
    if on:
        how, weight = f"is in {SIGNS[s]} on {y.name}'s {on[0]}", 0.75
    elif seen:
        how, weight = f"in {SIGNS[s]} aspects {y.name}'s {seen[0]} in {SIGNS[y.pts[seen[0]]]}", 0.6
    else:
        return []
    return [_link('saturn', 'lesson', weight,
                  f"{x.name} brings duty and lessons into {y.name}'s life. The bond matures slowly and rewards patience and reliability.",
                  f"{x.name}'s Saturn {how}.", 'modern synthesis (Saturn as karma, BPHS; drishti by sign)')]


def link_soul(a: Person, b: Person) -> List[Dict[str, Any]]:
    ka, kb = _karakas(a.c), _karakas(b.c)
    if not ka or not kb:
        return []
    a_ak, b_ak = a.c.sign(ka['ak']), b.c.sign(kb['ak'])
    out = []
    if a_ak == b_ak:
        out.append(_link('soul', 'bond', 0.8, f"{a.name} and {b.name} share the same soul's direction: what each of you is here to learn points the same way.",
                         f"Both Atmakarakas are in {SIGNS[a_ak]} ({a.name}: {ka['ak']}, {b.name}: {kb['ak']}).", 'Jaimini karakas, applied across two charts (modern synthesis)'))
    for x, kx, y, ky in ((a, ka, b, kb), (b, kb, a, ka)):
        ax = x.c.sign(kx['ak'])
        if ax == y.c.sign(ky['dk']):
            out.append(_link('soul', 'bond', 0.75, f"The soul's wish of {x.name} meets the place of the partner in {y.name}'s chart: a close, chosen bond.",
                             f"{x.name}'s Atmakaraka {kx['ak']} is in {SIGNS[ax]}, the sign of {y.name}'s Darakaraka {ky['dk']}.",
                             'Jaimini karakas, applied across two charts (modern synthesis)'))
        elif 'Lagna' in y.pts and ax == y.pts['Lagna']:
            out.append(_link('soul', 'bond', 0.7, f"What {x.name}'s soul seeks lands on {y.name}'s very self: {x.name} learns something essential through {y.name}.",
                             f"{x.name}'s Atmakaraka {kx['ak']} is in {SIGNS[ax]}, {y.name}'s Lagna.", 'Jaimini karakas, applied across two charts (modern synthesis)'))
    return out


def link_houses(x: Person, y: Person) -> List[Dict[str, Any]]:
    if not x.timed:
        return []
    h = (y.pts['Moon'] - E.sign_index(x.c.asc)) % 12 + 1
    simple, theme = HOUSE_MEANING[h]
    tone = 'lesson' if h in (6, 8, 12) else 'ease' if h in (1, 4, 5, 9, 11) else 'bond'
    return [_link('houses', tone, 0.6 if h in KARMIC_HOUSES else 0.45,
                  f"For {x.name}, {y.name} {simple}.",
                  f"{y.name}'s Moon ({SIGNS[y.pts['Moon']]}) falls in {x.name}'s {_ord(h)} house: {theme}"
                  + (f", a karmic house ({KARMIC_HOUSES[h]})" if h in KARMIC_HOUSES else '') + '.',
                  'classical bhava, applied across two charts (modern synthesis)')]


def link_stars(a: Person, b: Person) -> List[Dict[str, Any]]:
    sa, sb = min(int(a.c.lon['Moon'] / E.NAK_SPAN), 26), min(int(b.c.lon['Moon'] / E.NAK_SPAN), 26)
    out = []
    for x, y, s1, s2 in ((a, b, sa, sb), (b, a, sb, sa)):
        tara = TARA[(s2 - s1) % 27 % 9]
        tone, simple = TARA_SIMPLE[tara]
        out.append(_link('stars', tone, 0.5, f"For {x.name}, {y.name} {simple}.",
                         f"{y.name}'s birth star {E.NAKSHATRAS[s2]} is the {_ord((s2 - s1) % 27 + 1)} from {x.name}'s {E.NAKSHATRAS[s1]}: {tara} tara.",
                         'classical (tara, as in Ashtakoot)'))
    lord_a, lord_b = E.nakshatra_of(a.c.lon['Moon'])[2], E.nakshatra_of(b.c.lon['Moon'])[2]
    if lord_a == lord_b and sa != sb:
        out.append(_link('stars', 'bond', 0.6, f"{a.name} and {b.name} were born under stars ruled by the same planet: you move through life's chapters in step.",
                         f"Both birth stars are ruled by {lord_a} ({E.NAKSHATRAS[sa]}, {E.NAKSHATRAS[sb]}), so both Vimshottari cycles turn on the same lords.",
                         'classical (nakshatra lords)'))
    return out


def link_jupiter(x: Person, y: Person) -> List[Dict[str, Any]]:
    j = x.c.sign('Jupiter')
    for pt in ('Moon', 'Sun'):
        rel = (y.pts[pt] - j) % 12 + 1
        if rel in (1, 5, 9):
            return [_link('jupiter', 'ease', 0.6, f"{x.name} is a source of blessing, advice and protection for {y.name}.",
                          f"{y.name}'s {pt} ({SIGNS[y.pts[pt]]}) is {'with' if rel == 1 else 'in trine to'} {x.name}'s Jupiter ({SIGNS[j]}).",
                          'tradition-attributed (Bhrigu Nandi Nadi: Jupiter as jiva, trines act together)')]
    return []


def link_periods(a: Person, b: Person, now: datetime) -> List[Dict[str, Any]]:
    if not (a.c.birth_utc and b.c.birth_utc):
        return []
    ma, _ = E.current_dasha(E.vimshottari(a.c.birth_utc, a.c.lon['Moon']), now)
    mb, _ = E.current_dasha(E.vimshottari(b.c.birth_utc, b.c.lon['Moon']), now)
    if not ma or not mb:
        return []
    if ma.maha == mb.maha:
        return [_link('periods', 'bond', 0.55, f"{a.name} and {b.name} are living through the same chapter of life right now, so this bond is especially active.",
                      f"Both run {ma.maha} mahadasha now ({a.name} until {ma.end:%b %Y}, {b.name} until {mb.end:%b %Y}).", 'classical (Vimshottari)')]
    if mb.maha in FRIENDS.get(ma.maha, ()) and ma.maha in FRIENDS.get(mb.maha, ()):
        return [_link('periods', 'ease', 0.4, f"The chapters {a.name} and {b.name} are each living now support each other.",
                      f"{a.name} runs {ma.maha} and {b.name} runs {mb.maha} mahadasha: natural friends.", 'classical (Vimshottari, natural friendship)')]
    return []


def compare(chart_a: Dict[str, Any], chart_b: Dict[str, Any], relation: str = 'other', name_a: str = 'Person 1', name_b: str = 'Person 2',
            timed_a: bool = True, timed_b: bool = True, now: Optional[datetime] = None) -> Dict[str, Any]:
    """All links between two birth charts (from calculate_birth_chart), strongest first."""
    relation = relation if relation in RELATIONS else 'other'
    a, b = Person(name_a or 'Person 1', chart_a, timed_a), Person(name_b or 'Person 2', chart_b, timed_b)
    now = now or E.utcnow()
    links: List[Dict[str, Any]] = []
    links += link_relation(a, b, relation)
    links += link_nodes(a, b, a, b) + link_nodes(b, a, a, b)
    links += link_saturn(a, b) + link_saturn(b, a)
    links += link_soul(a, b)
    links += link_houses(a, b) + link_houses(b, a)
    links += link_jupiter(a, b) + link_jupiter(b, a)
    links += link_stars(a, b)
    links += link_periods(a, b, now)
    links.sort(key=lambda l: -l['weight'])
    merged: List[Dict[str, Any]] = []
    for l in links:  # the same meaning found both ways is said once, with both placements
        twin = next((m for m in merged if m['simple'] == l['simple']), None)
        if twin:
            twin['astro'] += ' ' + l['astro']
            twin['mutual'] = True
        else:
            merged.append(l)
    links = merged
    karmic = sum(1 for l in links if l['kind'] in ('relation', 'nodes', 'saturn', 'soul') or
                 (l['kind'] == 'houses' and any(f"{_ord(h)} house" in l['astro'] for h in KARMIC_HOUSES)))
    ease = sum(1 for l in links if l['tone'] == 'ease')
    lesson = sum(1 for l in links if l['tone'] == 'lesson')
    depth = 'deep' if karmic >= 4 else 'marked' if karmic >= 2 else 'light'
    nature = 'mostly easy' if ease >= lesson + 2 else 'mostly a lesson' if lesson >= ease + 2 else 'both easy and demanding'
    return {
        'relation': relation,
        'relation_label': RELATIONS[relation]['label'],
        'theme': RELATIONS[relation]['theme'],
        'depth': depth,
        'nature': nature,
        'counts': {'karmic': karmic, 'ease': ease, 'lesson': lesson},
        'summary': f"A {depth} karmic bond, {nature}.",
        'links': links,
        'birth_time_used': {'a': a.timed, 'b': b.timed},
    }


def reading_prompt(result: Dict[str, Any], name_a: str, name_b: str) -> str:
    facts = '\n'.join(f"- [{l['tone']}] {l['simple']} ({l['astro']})" for l in result['links'][:12])
    return f"""You are writing a short reading of the shared karmic journey of two people, in the tradition of Bhrigu Samhita and Nadi Jyotisha.

{name_b} is {name_a}'s {result['relation_label']}. The theme of this relationship is {result['theme']}.
Overall: {result['summary']}

Computed links between the two birth charts (write only from these; do not add any other placement):
{facts}

Write about 220 words in three short parts with these headings:
## What connects you
## What you came to learn together
## How to honour this bond

Rules:
- Plain words only. Do not name planets, signs, houses, nakshatras, taras or periods; describe what they mean.
- Speak to {name_a} as "you" and name {name_b}.
- Do not predict dates, death, illness, divorce or separation. Do not judge either person.
- Be warm and specific to the links above. If a link is a lesson, name it gently and say how to work with it.
"""
