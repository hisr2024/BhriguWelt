"""
Matchmaking API Routes
Kundali matching and compatibility analysis endpoints
"""
from flask import Blueprint, request, jsonify
from services.matchmaking_service import get_matchmaking_service
from services.astrology_calculator import get_astrology_calculator, get_astrology_dependency_error
from utils.astrology_helpers import dependency_error_response, get_cached_birth_data, handle_birth_chart_error
from utils.validators import sanitize_input
from utils.logger import setup_logger, log_exception
from utils.response_formatter import error_response

logger = setup_logger(__name__)

bp = Blueprint('matchmaking', __name__, url_prefix='/api/matchmaking')


@bp.route('/compatibility', methods=['POST'])
def calculate_compatibility():
    """
    Calculate compatibility between two individuals using Ashtakoot system
    
    Request JSON:
    {
        "person1": {
            "name": "Person 1",
            "date_of_birth": "1990-01-15",
            "time_of_birth": "14:30",
            "place_of_birth": "New Delhi, India",
            "latitude": 28.6139,
            "longitude": 77.2090
        },
        "person2": {
            "name": "Person 2",
            "date_of_birth": "1992-05-20",
            "time_of_birth": "10:15",
            "place_of_birth": "Mumbai, India",
            "latitude": 19.0760,
            "longitude": 72.8777
        },
        "mode": "hybrid"  // "online", "offline", or "hybrid"
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Request body is required'}), 400
        
        person1_data = data.get('person1')
        person2_data = data.get('person2')
        mode = data.get('mode', 'hybrid')
        
        calculator = get_astrology_calculator()
        if not calculator:
            return dependency_error_response(get_astrology_dependency_error())

        # Validate input
        if not person1_data or not person2_data:
            return jsonify({'error': 'Both person1 and person2 data required'}), 400
        
        required_fields = ['date_of_birth', 'time_of_birth', 'place_of_birth']
        for field in required_fields:
            if field not in person1_data or field not in person2_data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Validate mode
        if mode not in ['online', 'offline', 'hybrid']:
            return jsonify({'error': 'Mode must be online, offline, or hybrid'}), 400
        
        # Calculate compatibility
        matchmaking_service = get_matchmaking_service()
        result = matchmaking_service.calculate_compatibility(
            person1_data=person1_data,
            person2_data=person2_data,
            mode=mode
        )
        
        return jsonify(result), 200
        
    except KeyError as e:
        field = e.args[0] if e.args else "unknown"
        logger.warning("Missing required field: %s", field)
        return error_response(f"Missing required field: {field}", 400)
    except Exception as e:
        log_exception(logger, e, context="matchmaking.compatibility")
        return error_response("Compatibility calculation failed. Please try again later.", 500)


@bp.route('/ashtakoot', methods=['POST'])
def ashtakoot_analysis():
    """
    Get detailed Ashtakoot (8-fold) Guna Milan analysis

    Request JSON:
    {
        "person1": { birth details },
        "person2": { birth details }
    }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({'error': 'Request body is required'}), 400

        person1_data = data.get('person1')
        person2_data = data.get('person2')

        calculator = get_astrology_calculator()
        if not calculator:
            return dependency_error_response(get_astrology_dependency_error())

        # Validate input
        if not person1_data or not person2_data:
            return jsonify({'error': 'Both person1 and person2 data required'}), 400

        required_fields = ['date_of_birth', 'time_of_birth', 'place_of_birth']
        for field in required_fields:
            if field not in person1_data or field not in person2_data:
                return jsonify({'error': f'Missing required field: {field}'}), 400

        # Calculate compatibility to get ashtakoot details
        matchmaking_service = get_matchmaking_service()
        result = matchmaking_service.calculate_compatibility(
            person1_data=person1_data,
            person2_data=person2_data,
            mode='offline'  # Use offline mode for quick ashtakoot calculation
        )

        # Extract and return only ashtakoot details
        ashtakoot_response = {
            'ashtakoot_details': result.get('ashtakoot_details', {}),
            'ashtakoot_scores': result.get('ashtakoot_scores', {}),
            'total_score': result.get('ashtakoot_scores', {}).get('total_score', 0),
            'max_score': result.get('ashtakoot_scores', {}).get('max_score', 36),
            'compatibility_percentage': result.get('compatibility_percentage', 0)
        }

        return jsonify(ashtakoot_response), 200

    except KeyError as e:
        field = e.args[0] if e.args else "unknown"
        logger.warning("Missing required field: %s", field)
        return error_response(f"Missing required field: {field}", 400)
    except Exception as e:
        log_exception(logger, e, context="matchmaking.ashtakoot")
        return error_response("Ashtakoot analysis failed. Please try again later.", 500)


@bp.route('/quick-match', methods=['POST'])
def quick_match():
    """
    Quick compatibility check using just zodiac signs
    
    Request JSON:
    {
        "zodiac1": "Aries",
        "zodiac2": "Leo"
    }
    """
    try:
        data = request.get_json()
        
        zodiac1 = data.get('zodiac1')
        zodiac2 = data.get('zodiac2')
        
        if not zodiac1 or not zodiac2:
            return jsonify({'error': 'Both zodiac signs required'}), 400
        
        # Simple compatibility based on elements
        fire_signs = ['Aries', 'Leo', 'Sagittarius']
        earth_signs = ['Taurus', 'Virgo', 'Capricorn']
        air_signs = ['Gemini', 'Libra', 'Aquarius']
        water_signs = ['Cancer', 'Scorpio', 'Pisces']
        
        def get_element(sign):
            if sign in fire_signs:
                return 'Fire'
            elif sign in earth_signs:
                return 'Earth'
            elif sign in air_signs:
                return 'Air'
            elif sign in water_signs:
                return 'Water'
            return None
        
        element1 = get_element(zodiac1)
        element2 = get_element(zodiac2)
        
        # Element compatibility
        if element1 == element2:
            compatibility = 85
            message = "Excellent match! Same element creates natural understanding."
        elif (element1 == 'Fire' and element2 == 'Air') or \
             (element1 == 'Air' and element2 == 'Fire'):
            compatibility = 80
            message = "Great match! Fire and Air energize each other."
        elif (element1 == 'Earth' and element2 == 'Water') or \
             (element1 == 'Water' and element2 == 'Earth'):
            compatibility = 75
            message = "Very good match! Earth and Water nurture each other."
        elif (element1 == 'Fire' and element2 == 'Earth') or \
             (element1 == 'Earth' and element2 == 'Fire'):
            compatibility = 60
            message = "Moderate match. Fire and Earth need balance."
        elif (element1 == 'Air' and element2 == 'Water') or \
             (element1 == 'Water' and element2 == 'Air'):
            compatibility = 55
            message = "Moderate match. Air and Water require effort."
        elif (element1 == 'Fire' and element2 == 'Water') or \
             (element1 == 'Water' and element2 == 'Fire'):
            compatibility = 50
            message = "Challenging match. Fire and Water oppose each other."
        else:
            compatibility = 65
            message = "Average match with potential."
        
        return jsonify({
            'status': 'success',
            'zodiac1': zodiac1,
            'zodiac2': zodiac2,
            'element1': element1,
            'element2': element2,
            'compatibility_percentage': compatibility,
            'message': message,
            'note': 'For detailed compatibility, provide full birth details.'
        }), 200
        
    except Exception as e:
        log_exception(logger, e, context="matchmaking.quick_match")
        return error_response("Quick match failed. Please try again later.", 500)


@bp.route('/doshas', methods=['POST'])
def check_doshas():
    """
    Check for marriage doshas (Mangal Dosha, Nadi Dosha, etc.)
    
    Request JSON:
    {
        "date_of_birth": "1990-01-15",
        "time_of_birth": "14:30",
        "place_of_birth": "New Delhi, India"
    }
    """
    try:
        data = request.get_json()
        
        calculator = get_astrology_calculator()
        cached_birth_data = get_cached_birth_data(data)
        if not calculator and not cached_birth_data:
            return dependency_error_response(get_astrology_dependency_error())

        if calculator:
            chart = calculator.calculate_birth_chart(
                date_of_birth=data['date_of_birth'],
                time_of_birth=data['time_of_birth'],
                place=data['place_of_birth'],
                timezone_override=sanitize_input(data['timezone'], max_length=64)
                if data.get('timezone') else None
            )

            # Check for errors in birth chart calculation
            error_response_tuple = handle_birth_chart_error(chart)
            if error_response_tuple:
                return error_response_tuple
        else:
            chart = cached_birth_data

        # Check Mangal Dosha
        matchmaking_service = get_matchmaking_service()
        mars_house = matchmaking_service._get_planet_house(chart, 'Mars')
        mangal_houses = [1, 2, 4, 7, 8, 12]
        mangal_dosha = mars_house in mangal_houses
        
        doshas = {
            'mangal_dosha': {
                'present': mangal_dosha,
                'mars_house': mars_house,
                'severity': 'high' if mangal_dosha and mars_house in [1, 4, 7, 8] else 'moderate' if mangal_dosha else 'none',
                'description': f'Mars in house {mars_house}' + 
                             (' - Mangal Dosha present' if mangal_dosha else ' - No Mangal Dosha'),
                'remedies': [
                    'Chant Hanuman Chalisa daily',
                    'Visit Hanuman temple on Tuesdays',
                    'Wear red coral gemstone after consultation',
                    'Fast on Tuesdays',
                    'Donate red lentils and jaggery'
                ] if mangal_dosha else []
            }
        }
        
        return jsonify({
            'status': 'success',
            'doshas': doshas,
            'chart_summary': {
                'zodiac_sign': chart['zodiac_sign'],
                'moon_sign': chart['moon_sign'],
                'nakshatra': chart['nakshatra']
            }
        }), 200
        
    except Exception as e:
        log_exception(logger, e, context="matchmaking.doshas")
        return error_response("Dosha check failed. Please try again later.", 500)


@bp.route('/remedies', methods=['POST'])
def get_remedies():
    """
    Get Vedic remedies for improving compatibility
    
    Request JSON:
    {
        "compatibility_score": 18,
        "doshas": ["mangal_dosha"],
        "weak_kutas": ["nadi", "bhakoot"]
    }
    """
    try:
        data = request.get_json()
        
        score = data.get('compatibility_score', 0)
        doshas = data.get('doshas', [])
        weak_kutas = data.get('weak_kutas', [])
        
        remedies = {
            'mantras': [],
            'gemstones': [],
            'rituals': [],
            'charitable_acts': [],
            'lifestyle': []
        }
        
        # General remedies for low score
        if score < 18:
            remedies['mantras'].append({
                'name': 'Mahamrityunjaya Mantra',
                'description': 'Chant 108 times daily for harmony',
                'count': 108
            })
            remedies['rituals'].append({
                'name': 'Rudrabhishek',
                'description': 'Perform on Mondays for removing obstacles',
                'frequency': 'Monthly'
            })
        
        # Mangal Dosha remedies
        if 'mangal_dosha' in doshas:
            remedies['mantras'].append({
                'name': 'Hanuman Chalisa',
                'description': 'Recite daily to pacify Mars',
                'count': 1
            })
            remedies['gemstones'].append({
                'name': 'Red Coral',
                'description': 'Wear in ring finger after proper energization',
                'weight': '5-7 carats'
            })
            remedies['charitable_acts'].append({
                'name': 'Feed monkeys',
                'description': 'Feed monkeys with jaggery and gram on Tuesdays',
                'frequency': 'Weekly'
            })
        
        # Nadi Dosha remedies
        if 'nadi' in weak_kutas:
            remedies['rituals'].append({
                'name': 'Nadi Nivarana Puja',
                'description': 'Special puja for removing Nadi Dosha',
                'frequency': 'One time before marriage'
            })
            remedies['charitable_acts'].append({
                'name': 'Donate grains',
                'description': 'Donate wheat and rice to Brahmins',
                'frequency': 'Once'
            })
        
        # Bhakoot remedies
        if 'bhakoot' in weak_kutas:
            remedies['mantras'].append({
                'name': 'Chandra Mantra',
                'description': 'Om Chandraya Namaha - 108 times on Mondays',
                'count': 108
            })
            remedies['gemstones'].append({
                'name': 'Pearl',
                'description': 'Wear pearl for Moon\'s blessings',
                'weight': '5 carats'
            })
        
        # General lifestyle recommendations
        remedies['lifestyle'].extend([
            {
                'practice': 'Compatibility meditation',
                'description': 'Both partners meditate together daily'
            },
            {
                'practice': 'Temple visits',
                'description': 'Visit Shiva-Parvati temple together'
            },
            {
                'practice': 'Fasting',
                'description': 'Observe fasts on auspicious days'
            }
        ])
        
        return jsonify({
            'status': 'success',
            'remedies': remedies,
            'note': 'Consult a qualified astrologer before performing remedies'
        }), 200
        
    except Exception as e:
        log_exception(logger, e, context="matchmaking.remedies")
        return error_response("Remedies generation failed. Please try again later.", 500)


@bp.route('/karmic-bond', methods=['POST'])
def karmic_bond():
    """
    Shared karmic journey of two people: computed links between the two charts,
    plus a short reading written once per pair and relation, then cached.

    Request JSON: {"person1": {birth details, name}, "person2": {...},
                   "relation": "father|mother|child|sibling|partner|friend|colleague|teacher|other",
                   "reading": true}
    person2 is the person1's <relation>.
    """
    import json
    from services.karmic_bond import RELATIONS, compare, reading_prompt
    from services.matchmaking_service import _coords
    try:
        data = request.get_json(silent=True) or {}
        p1, p2 = data.get('person1') or {}, data.get('person2') or {}
        relation = str(data.get('relation') or 'other').lower()
        if relation not in RELATIONS:
            return error_response('Unknown relation', 400)
        for p in (p1, p2):
            if not p.get('date_of_birth') or not p.get('place_of_birth'):
                return error_response('Date and place of birth are needed for both people', 400)
        calculator = get_astrology_calculator()
        if not calculator:
            return dependency_error_response(get_astrology_dependency_error())

        def chart_of(p):
            lat, lon = _coords(p)
            chart = calculator.calculate_birth_chart(
                date_of_birth=p['date_of_birth'], time_of_birth=p.get('time_of_birth') or '12:00',
                place=p['place_of_birth'], latitude=lat, longitude=lon, timezone_override=p.get('timezone') or None)
            if isinstance(chart, dict) and chart.get('error'):
                raise ValueError(chart['error'].get('message', 'Birth chart could not be calculated'))
            return chart

        name1 = sanitize_input(str(p1.get('name') or '').strip())[:40] or 'Person 1'
        name2 = sanitize_input(str(p2.get('name') or '').strip())[:40] or 'Person 2'
        result = compare(chart_of(p1), chart_of(p2), relation, name1, name2,
                         timed_a=bool(p1.get('time_of_birth')), timed_b=bool(p2.get('time_of_birth')))

        result['reading'] = None
        if data.get('reading', True) and result['links']:
            result['reading'] = _karmic_bond_reading(result, p1, p2, relation, name1, name2, reading_prompt, json)
        return jsonify({'status': 'success', **result}), 200
    except ValueError as e:
        return error_response(str(e), 400)
    except Exception as e:
        log_exception(logger, e, context="matchmaking.karmic_bond")
        return error_response("The karmic bond could not be worked out. Please try again later.", 500)


def _karmic_bond_reading(result, p1, p2, relation, name1, name2, reading_prompt, json):
    """Written once per pair, relation and names; later requests read it from the database."""
    from models import BhriguPredictionCache, db
    from services.matchmaking_service import _coords
    key = {
        'date_of_birth': f"{p1.get('date_of_birth')}|{p2.get('date_of_birth')}",
        'time_of_birth': f"{p1.get('time_of_birth') or ''}|{p2.get('time_of_birth') or ''}",
        'latitude': f"{_coords(p1)[0]}|{_coords(p2)[0]}",
        'longitude': f"{_coords(p1)[1]}|{_coords(p2)[1]}",
        'place_of_birth': f"{p1.get('place_of_birth')}|{p2.get('place_of_birth')}",
    }
    digest = BhriguPredictionCache.create_hash(key, 'karmic_bond', f"{relation}|{name1}|{name2}|bond:1")
    try:
        row = BhriguPredictionCache.query.filter_by(birth_data_hash=digest, category='karmic_bond').first()
        if row:
            row.access_count = (row.access_count or 0) + 1
            db.session.commit()
            return json.loads(row.prediction_data).get('reading')
    except Exception as e:  # a cache problem must not block the reading
        db.session.rollback()
        logger.warning("Karmic bond cache read failed: %s", e)
    try:
        from services.openai_service import get_openai_service
        text = get_openai_service().generate_prediction(reading_prompt(result, name1, name2), {'category': 'karmic_bond'},
                                                        max_tokens=700, allow_fallback=False)
    except Exception as e:
        logger.warning("Karmic bond reading unavailable: %s", e)
        return None
    text = text.get('text') if isinstance(text, dict) else text
    if not text or not str(text).strip():
        return None
    try:
        db.session.add(BhriguPredictionCache(birth_data_hash=digest, category='karmic_bond', question=relation,
                                             prediction_data=json.dumps({'reading': text}), ai_model='karmic_bond'))
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logger.warning("Karmic bond cache write failed: %s", e)
    return text
