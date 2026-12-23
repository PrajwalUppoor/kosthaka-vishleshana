"""Published celebrity horoscopes against the program: positions, then exactly who has each yoga.

The WHO_HAS sets were worked out by hand from the printed charts and the definitions in the notes, not copied from the
program's output. They are exact, so both a missing yoga and an invented one fail.
"""
from functools import cache

import pytest
from celebrities import EXAMPLES

from jyotish.calc import chart as chart_module
from jyotish.calc.chart import compute_chart
from jyotish.constants import NAKSHATRAS, NINE, SIGNS
from jyotish.rules.matching import compare
from jyotish.rules.yogas import find_yogas

EVERY = set(EXAMPLES)
RAO = "Narasimha Rao (cast for 1021)"


@cache
def chart_of(key):
    return compute_chart(EXAMPLES[key].birth)


@cache
def yogas(key):
    return {f.id: f for f in find_yogas(chart_of(key), EXAMPLES[key].gender)}


@pytest.mark.parametrize("key", EXAMPLES)
def test_chart_matches_the_published_one(key):
    example, chart = EXAMPLES[key], chart_of(key)
    got = {p.name: SIGNS[p.sign] for p in [chart.lagna, *chart.planets]}
    assert got == {name: SIGNS[sign] for name, sign in example.printed.items()}
    if key != "Morarji Desai":  # that page does not mark retrograde planets
        assert {p.name for p in chart.planets if p.retrograde} == example.retrograde


@pytest.mark.parametrize("key,degrees", [
    ("Indira Gandhi", {"Lagna": "28-05", "Sun": "4-04", "Moon": "5-35", "Mars": "16-23", "Mercury": "13-11",
                       "Jupiter": "15-00", "Venus": "20-57", "Saturn": "21-48", "Rahu": "10-34"})])
def test_degrees_match_where_the_book_prints_them(key, degrees):
    chart = chart_of(key)
    for name, text in degrees.items():
        whole, minutes = map(int, text.split("-"))
        point = chart.lagna if name == "Lagna" else chart.planet(name)
        # The Lagna moves a degree in four minutes and the book rounds the place, so it gets more room
        assert point.degree == pytest.approx(whole + minutes / 60, abs=.75 if name == "Lagna" else .1), name


# The yoga each page was chosen to teach
@pytest.mark.parametrize("key,yoga", [
    ("Akshay Kumar", "mahapurusha-ruchaka"), ("M S Dhoni", "mahapurusha-bhadra"), ("Jayalalithaa", "mahapurusha-hamsa"),
    ("Jawaharlal Nehru", "mahapurusha-malavya"), ("Karunanidhi", "mahapurusha-sasa"), (RAO, "sunapha"),
    ("Sanjay Gandhi", "anapha"), ("Bill Gates", "kemadruma-cancelled"), ("A R Rahman", "gajakesari-partial"),
    ("Govind Ballabh Pant", "adhi-mild"), ("Bill Gates", "chandra-mangala"), ("Vijay Mallya", "sakata"), (RAO, "amala"),
    ("Shammi Kapoor", "vesi"), ("Sri Aurobindo", "vosi"), ("Bill Clinton", "ubhayachari"), ("Narendra Modi", "budhaditya"),
    ("Indira Gandhi", "maha-raja"), ("Indira Gandhi", "raja-moon-saturn"), ("Bhaktivedanta Swami", "debility-venus"),
    ("Vallabhbhai Patel", "vipareeta-harsha"), ("Bansi Lal", "vipareeta-sarala"), ("Bansi Lal", "vipareeta-vimala"),
    ("J T Chitnis", "shubha-kartari"), ("Ramakrishna Hegde", "papa-kartari"),
])
def test_the_yoga_the_page_teaches_is_found(key, yoga):
    assert yoga in yogas(key)


WHO_HAS = {
    "mahapurusha-ruchaka": {"Akshay Kumar", "Karunanidhi", "Narendra Modi"},
    "mahapurusha-bhadra": {"M S Dhoni", "Bill Gates", RAO, "Bhaktivedanta Swami"},
    "mahapurusha-hamsa": {"Jayalalithaa", "Sri Aurobindo"},
    "mahapurusha-malavya": {"Jayalalithaa", "Jawaharlal Nehru", "Sanjay Gandhi"},
    "mahapurusha-sasa": {"Karunanidhi"},
    "yogakaraka-mars": {"Jawaharlal Nehru", "Karunanidhi", "Sri Aurobindo", "Indira Gandhi", "Bal Gangadhar Tilak", "Bansi Lal"},
    "yogakaraka-saturn": {"Vallabhbhai Patel"},
    "yogakaraka-venus": {"Sanjay Gandhi", "Vijay Mallya"},
    "raja-5-9": {"J T Chitnis", "Bill Gates", "Vijay Mallya", "Sri Aurobindo"},
    "raja-10": {"Jayalalithaa", "Karunanidhi", "A R Rahman", "Rabindranath Tagore"},
    "raja-fallen-6": set(), "raja-fallen-8": set(), "raja-fallen-12": set(),
    "maha-raja": {"Rabindranath Tagore", "Indira Gandhi"},
    "duradhara": {"Akshay Kumar", "Karunanidhi"},
    "sunapha": {"Jawaharlal Nehru", "Bansi Lal", RAO, "A R Rahman", "Rabindranath Tagore"},
    "anapha": {"Jayalalithaa", "Vallabhbhai Patel", "Ramakrishna Hegde", "Sanjay Gandhi", "Vijay Mallya", "Indira Gandhi",
               "Morarji Desai"},
    "kemadruma": set(),
    "kemadruma-cancelled": {"M S Dhoni", "J T Chitnis", "Bill Gates", "Govind Ballabh Pant", "Shammi Kapoor",
                            "Sri Aurobindo", "Bill Clinton", "Narendra Modi", "Bhaktivedanta Swami", "Bal Gangadhar Tilak"},
    "gajakesari": {"M S Dhoni", "Karunanidhi"},
    "gajakesari-partial": {"Akshay Kumar", RAO, "A R Rahman", "Bill Clinton", "Narendra Modi", "Bhaktivedanta Swami",
                           "Bal Gangadhar Tilak"},
    "adhi": {"J T Chitnis", "Bill Gates", "Bill Clinton"},
    "adhi-mild": {"Jayalalithaa", "Jawaharlal Nehru", "Karunanidhi", RAO, "Govind Ballabh Pant", "Vijay Mallya",
                  "Shammi Kapoor", "Sri Aurobindo", "Morarji Desai"},
    "dhana-moon": {"Akshay Kumar", "Ramakrishna Hegde", RAO, "Sanjay Gandhi"},
    "amala": {"Akshay Kumar", "Jayalalithaa", "Karunanidhi", RAO, "Sanjay Gandhi", "Bill Gates", "A R Rahman",
              "Bhaktivedanta Swami"},
    "subha": {"J T Chitnis", "A R Rahman"},
    "vesi": {"Jayalalithaa", "Bansi Lal", "Shammi Kapoor", "Indira Gandhi", "Bhaktivedanta Swami"},
    "vosi": {"Ramakrishna Hegde", RAO, "Bill Gates", "A R Rahman", "Vijay Mallya", "Sri Aurobindo", "Narendra Modi",
             "Morarji Desai", "Bal Gangadhar Tilak"},
    "ubhayachari": {"Akshay Kumar", "M S Dhoni", "Jawaharlal Nehru", "Karunanidhi", "J T Chitnis", "Sanjay Gandhi",
                    "Govind Ballabh Pant", "Bill Clinton"},
    "budhaditya": {"M S Dhoni", "Jayalalithaa", "Vallabhbhai Patel", "Bansi Lal", "Sanjay Gandhi", "Govind Ballabh Pant",
                   "Vijay Mallya", "Shammi Kapoor", "Sri Aurobindo", "Narendra Modi", "Indira Gandhi", "Rabindranath Tagore"},
    "chandra-mangala": {"Jayalalithaa", "Bill Gates", "Narendra Modi", "Bhaktivedanta Swami"},
    "sakata": {"Jawaharlal Nehru", "Bill Gates", "Govind Ballabh Pant", "Vijay Mallya", "Shammi Kapoor", "Sri Aurobindo"},
    "debility-sun": {"Vallabhbhai Patel", "Bill Gates", "Shammi Kapoor"},
    "debility-moon": {"Vallabhbhai Patel", "Narendra Modi"},
    "debility-mars": {"J T Chitnis", "Govind Ballabh Pant", "Sri Aurobindo"},
    "debility-mercury": set(),
    "debility-jupiter": {"Ramakrishna Hegde"},
    "debility-venus": {"Bansi Lal", "Govind Ballabh Pant", "Bill Clinton", "Bhaktivedanta Swami"},
    "debility-saturn": set(),
    "kuja": {"Karunanidhi", "Bansi Lal", "Sanjay Gandhi", "Rabindranath Tagore", "Bal Gangadhar Tilak"},
    "kuja-relieved": {"Akshay Kumar", "Bill Gates", "Sri Aurobindo", "Bill Clinton", "Narendra Modi", "Morarji Desai"},
    "kuja-2": {"J T Chitnis", RAO, "Indira Gandhi"},
    "vipareeta-harsha": {"Jawaharlal Nehru", "Vallabhbhai Patel", "Ramakrishna Hegde", RAO, "A R Rahman", "Shammi Kapoor",
                         "Sri Aurobindo", "Rabindranath Tagore", "Bhaktivedanta Swami"},
    "vipareeta-sarala": {"Bansi Lal", "A R Rahman", "Morarji Desai"},
    "vipareeta-vimala": {"Bansi Lal", "Vijay Mallya", "Bill Clinton", "Bal Gangadhar Tilak"},
    "shubha-kartari": {"Akshay Kumar", "Karunanidhi", "Bansi Lal", "J T Chitnis", "Ramakrishna Hegde", "Sanjay Gandhi"},
    "papa-kartari": {"Jawaharlal Nehru", "Karunanidhi", "Vallabhbhai Patel", "Ramakrishna Hegde", "Sanjay Gandhi",
                     "A R Rahman", "Shammi Kapoor", "Indira Gandhi", "Rabindranath Tagore"},
    "dhana-lords": {"M S Dhoni", "Karunanidhi", "Vallabhbhai Patel", "Bansi Lal", "J T Chitnis", "Ramakrishna Hegde",
                    "Indira Gandhi", "Morarji Desai"},
    # Vrishabha, Kanya, Vrischika and Meena Lagnas, where one planet rules both houses, when no two lords are linked
    "dhana-lagna": {"Akshay Kumar", RAO, "Govind Ballabh Pant", "Bill Clinton", "Narendra Modi", "Rabindranath Tagore"},
    "arishta": EVERY,  # so common that the links themselves are checked below
    "arishta-lagna": set(),
    # Shammi Kapoor has the three odd signs too, but was born at night
    "mahabhagya": {"Morarji Desai", "Indira Gandhi"},
    "jaya": {"Bhaktivedanta Swami"},  # Venus fallen and Mercury exalted, together in Kanya
}


@pytest.mark.parametrize("yoga", WHO_HAS)
def test_exactly_the_right_people_have_it(yoga):
    assert {key for key in EVERY if yoga in yogas(key)} == WHO_HAS[yoga]


def test_every_yoga_the_program_can_name_is_in_the_table():
    named = {f for key in EVERY for f in yogas(key)}
    pairs = {f for f in named if f.startswith("raja-") and f not in WHO_HAS}
    assert named - pairs <= set(WHO_HAS)
    assert all(len(f.split("-")) == 3 for f in pairs)  # angle and trine lords, checked below


@pytest.mark.parametrize("key,pairs", [
    # Lagna, then the angle and trine lords that meet
    ("M S Dhoni", {"raja-jupiter-saturn"}),           # Kanya: 4/7 lord Jupiter with 5th lord Saturn
    ("Jawaharlal Nehru", set()),                      # Karka: none of the lords meet
    ("Indira Gandhi", {"raja-moon-saturn", "raja-jupiter-venus"}),  # Karka: exchanges, 1st with 7th and 9th with 4th
    ("Rabindranath Tagore", {"raja-moon-jupiter", "raja-mars-mercury"}),  # Meena: exchanges, 1st-5th and 9th-4th
    ("Narendra Modi", {"raja-moon-mars", "raja-jupiter-venus", "raja-jupiter-saturn"}),  # Vrischika
    ("Akshay Kumar", set()), ("Vijay Mallya", set()), ("A R Rahman", set()),
])
def test_angle_and_trine_lords(key, pairs):
    found = {f for f in yogas(key) if f.startswith("raja-") and f not in WHO_HAS}
    assert found == pairs


def test_reasons_given_match_the_page():
    assert "Saturn and Moon exchange signs" in yogas("Indira Gandhi")["raja-moon-saturn"].evidence
    maha = " ".join(yogas("Indira Gandhi")["maha-raja"].evidence)
    assert "Saturn" in maha and "Mercury" in maha
    # Santhanam: the fallen Venus is redeemed by the exalted Mercury beside it
    venus = yogas("Bhaktivedanta Swami")["debility-venus"]
    assert venus.name == "Neecha Bhanga for Venus" and any("Mercury" in c for c in venus.counter)


@pytest.mark.parametrize("key,kind,houses", [
    ("J T Chitnis", "shubha", ["2nd"]), ("Akshay Kumar", "shubha", ["10th"]), ("Bansi Lal", "shubha", ["1st"]),
    ("Ramakrishna Hegde", "shubha", ["8th"]), ("Ramakrishna Hegde", "papa", ["1st", "7th", "9th", "11th"]),
    ("Jawaharlal Nehru", "papa", ["1st", "4th"]), ("Indira Gandhi", "papa", ["1st"]), ("A R Rahman", "papa", ["10th"]),
    ("Sanjay Gandhi", "shubha", ["9th"]), ("Sanjay Gandhi", "papa", ["6th"]),
])
def test_kartari_names_the_hemmed_houses(key, kind, houses):
    evidence = yogas(key)[f"{kind}-kartari"].evidence
    assert [e.split()[1] for e in evidence] == houses


def test_kartari_names_the_planets_on_each_side():
    assert yogas("Ramakrishna Hegde")["papa-kartari"].evidence[1] == (
        "The 7th house, holding Moon, has Mars behind it and Rahu ahead")


_SHORT = dict(Su="Sun", Mo="Moon", Ma="Mars", Me="Mercury", Ju="Jupiter", Ve="Venus", Sa="Saturn")
LINKS = {  # key: (dhana links, arishta links), worked out by hand from the printed charts
    "Akshay Kumar": ("", "Su-Ve Me-Sa"),
    "M S Dhoni": ("Mo-Sa", "Su-Me Ju-Sa"),
    "Jayalalithaa": ("", "Ma-Me"),
    "Jawaharlal Nehru": ("", "Me-Ve"),
    "Karunanidhi": ("Su-Ju", "Mo-Ju Me-Sa"),
    "Vallabhbhai Patel": ("Me-Ju", "Me-Ve Su-Ve Me-Ju Su-Ju Ju-Ve Ma-Sa"),
    "Bansi Lal": ("Ma-Me", "Ma-Sa Ju-Ve"),
    "J T Chitnis": ("Ma-Ve Ma-Sa Mo-Sa", "Ma-Ve Ma-Sa Ve-Sa"),
    "Ramakrishna Hegde": ("Me-Ju", "Me-Ve Ju-Ve Me-Ju Ma-Sa Mo-Ve"),
    RAO: ("", "Ma-Ju"),
    "Sanjay Gandhi": ("", "Su-Me Ju-Ve"),
    "Bill Gates": ("", "Ma-Me Ve-Sa"),
    "A R Rahman": ("", "Me-Ve Ma-Me"),
    "Govind Ballabh Pant": ("", "Ma-Sa Su-Me"),
    "Vijay Mallya": ("", "Su-Me Me-Ve"),
    "Shammi Kapoor": ("", "Me-Ve"),
    "Sri Aurobindo": ("", "Ma-Ju Me-Ve Mo-Sa Mo-Ju"),
    "Bill Clinton": ("", "Me-Sa Ma-Ve"),
    "Narendra Modi": ("", "Ve-Sa Su-Me Mo-Ma Ju-Ve"),
    "Indira Gandhi": ("Su-Ju Su-Ma Ju-Ve", "Me-Ju Mo-Sa Ju-Ve"),
    "Morarji Desai": ("Ma-Ve", "Ma-Me Ma-Ve Me-Ve Ma-Ju Ju-Ve Ve-Sa"),
    "Rabindranath Tagore": ("", "Su-Me Me-Ve"),
    "Bhaktivedanta Swami": ("", "Mo-Ma Me-Ve"),
    "Bal Gangadhar Tilak": ("", "Mo-Ju Me-Sa"),
}


@pytest.mark.parametrize("key", EXAMPLES)
def test_exactly_the_right_lords_are_linked(key):
    for yoga, links in zip(("dhana-lords", "arishta"), LINKS[key]):
        finding = yogas(key).get(yoga)
        # Each link reads "Mars and Venus are together ...: ..."; lines on a single planet have no "and" there
        words = [e.split() for e in finding.evidence] if finding else []
        found = sorted(sorted((w[0], w[2])) for w in words if w[1] == "and")
        assert found == sorted(sorted(_SHORT[p] for p in link.split("-")) for link in links.split()), yoga


def test_links_name_the_kind_and_the_houses():
    assert "Venus and Saturn exchange signs: Venus rules the 5th and 12th, Saturn rules the 8th and 9th" in (
        yogas("Morarji Desai")["arishta"].evidence)
    assert "Sun and Jupiter aspect each other: Sun rules the 2nd, Jupiter rules the 9th" in (
        yogas("Indira Gandhi")["dhana-lords"].evidence)
    # One planet ruling both kinds of house
    assert "Jupiter alone rules the 6th and 9th" in yogas("Indira Gandhi")["arishta"].evidence
    assert yogas("Akshay Kumar")["dhana-lagna"].evidence[0] == "Jupiter alone rules the 2nd and 5th"


def test_links_are_weighed_by_strength():
    # Desai: exalted Mars, Jupiter and Saturn soften the links. Rahman: nothing linked is in its own or exaltation sign.
    assert yogas("Morarji Desai")["arishta"].tone == "mixed" and yogas("Morarji Desai")["arishta"].counter
    assert yogas("A R Rahman")["arishta"].tone == "challenging" and not yogas("A R Rahman")["arishta"].counter
    # Desai's Mars and Venus make money links from the 8th house
    assert yogas("Morarji Desai")["dhana-lords"].tone == "mixed"


def test_mahabhagya_follows_gender_and_time_of_day():
    def has(key, gender):
        return "mahabhagya" in {f.id for f in find_yogas(chart_of(key), gender)}
    assert has("Morarji Desai", "Male") and not has("Morarji Desai", "Female")
    assert has("Indira Gandhi", "Female") and not has("Indira Gandhi", "Male")
    # The notes define it only for men and women, so nothing is claimed otherwise
    assert not any(has(key, gender) for key in EVERY for gender in ("Other", ""))


def test_day_and_night_births():
    night = {"Jawaharlal Nehru", "J T Chitnis", "Bill Gates", "Shammi Kapoor", "Sri Aurobindo", "Indira Gandhi",
             "Rabindranath Tagore", "Vallabhbhai Patel"}
    # Bansi Lal was born at 06:00: the Sun was visible from 05:59, though its centre reached the horizon at 06:03
    assert {key for key in EVERY if not chart_of(key).day_birth} == night


# Results that no published example shows, so the charts below are invented

SIGN = {name: i for i, name in enumerate("Ar Ta Ge Cn Le Vi Li Sc Sg Cp Aq Pi".split())}


@pytest.fixture
def placed(monkeypatch):
    """Build a chart from signs alone: placed('Cn', Sun='Ar', ...)."""
    def build(lagna, **signs):
        spots = {name: SIGN[signs[name]] * 30 + 15 for name in NINE}
        monkeypatch.setattr(chart_module.eph, "ascendant", lambda *_: SIGN[lagna] * 30 + 15)
        monkeypatch.setattr(chart_module.eph, "position", lambda _, name: (spots[name], 1))
        return {f.id: f for f in find_yogas(compute_chart(EXAMPLES["M S Dhoni"].birth))}
    return build


ALONE = dict(Sun="Le", Moon="Ge", Mars="Aq", Mercury="Vi", Jupiter="Sg", Venus="Vi", Saturn="Pi", Rahu="Cn", Ketu="Cp")


def test_kemadruma_forms_only_when_the_moon_has_no_support(placed):
    assert "kemadruma" in placed("Ar", **ALONE)  # Rahu beside the Moon does not help
    for rescue in (dict(Saturn="Cp"), dict(Venus="Ge")):
        found = placed("Ar", **{**ALONE, **rescue})
        assert "kemadruma" not in found and "kemadruma-cancelled" in found
    assert "sunapha" in placed("Ar", **{**ALONE, "Saturn": "Cn"})


def test_subha_from_benefics_on_both_sides_of_the_lagna(placed):
    base = {**ALONE, "Sun": "Ar", "Moon": "Pi", "Mercury": "Ar", "Jupiter": "Vi", "Venus": "Cn", "Rahu": "Sg", "Ketu": "Ge"}
    assert "subha" in placed("Le", **base)
    assert "subha" not in placed("Le", **{**base, "Mars": "Vi"})
    assert "subha" not in placed("Le", **{**base, "Venus": "Ge"})


def test_fallen_dusthana_lord_must_aspect_the_lagna(placed):
    base = {**ALONE, "Jupiter": "Cp", "Ketu": "Ta", "Rahu": "Sc"}
    assert "raja-fallen-6" in placed("Cn", **base)      # Jupiter rules the 6th and faces the Lagna
    assert "raja-fallen-6" not in placed("Cn", **{**base, "Jupiter": "Aq"})
    assert "raja-fallen-12" not in placed("Ar", **base)  # rules the 12th, but its aspects miss the Lagna


def test_sakata_counts_the_12th_from_jupiter(placed):
    # The celebrities cover the 6th and 8th
    assert "sakata" in placed("Ar", **{**ALONE, "Jupiter": "Cn"})
    assert "sakata" not in placed("Ar", **{**ALONE, "Jupiter": "Le"})


def test_jaya_needs_both_a_fallen_6th_lord_and_an_exalted_10th_lord(placed):
    base = {**ALONE, "Mars": "Cn", "Jupiter": "Cn", "Rahu": "Sc", "Ketu": "Ta"}  # Mithuna: 6th lord Mars, 10th lord Jupiter
    assert "jaya" in placed("Ge", **base)
    assert "jaya" not in placed("Ge", **{**base, "Mars": "Le"})
    assert "jaya" not in placed("Ge", **{**base, "Jupiter": "Le"})


def test_a_mixed_side_does_not_make_a_kartari(placed):
    base = dict(Sun="Li", Moon="Ta", Mars="Sg", Mercury="Li", Jupiter="Ge", Venus="Le", Saturn="Sg", Rahu="Aq", Ketu="Le")
    assert "shubha-kartari" not in placed("Cn", **base)  # Jupiter on one side, Venus with Ketu on the other
    assert "shubha-kartari" in placed("Cn", **{**base, "Rahu": "Pi", "Ketu": "Vi"})


def test_no_arishta_without_a_link(placed):
    apart = dict(Sun="Ar", Moon="Ta", Mars="Ge", Mercury="Pi", Jupiter="Le", Venus="Ar", Saturn="Cn", Rahu="Sg", Ketu="Ge")
    found = placed("Cn", **apart)  # Karka: Jupiter rules the 6th and 9th, Saturn the 7th and 8th, whatever the chart
    assert "arishta" not in found and found["arishta-lagna"].tone == "neutral"
    found = placed("Pi", **apart)  # Meena: no planet rules both kinds of house
    assert "arishta" not in found and "arishta-lagna" not in found


# Matching. The folder holds no published match, so these lists are the common traditional tables, written out by star.

GANA = {"Deva": "Ashwini Mrigashira Punarvasu Pushya Hasta Swati Anuradha Shravana Revati".split(),
        "Manushya": ["Bharani", "Rohini", "Ardra", "Purva Phalguni", "Uttara Phalguni", "Purva Ashadha",
                     "Uttara Ashadha", "Purva Bhadrapada", "Uttara Bhadrapada"],
        "Rakshasa": "Krittika Ashlesha Magha Chitra Vishakha Jyeshtha Mula Dhanishta Shatabhisha".split()}
NADI = {"Adi": ["Ashwini", "Ardra", "Punarvasu", "Uttara Phalguni", "Hasta", "Jyeshtha", "Mula", "Shatabhisha",
                "Purva Bhadrapada"],
        "Madhya": ["Bharani", "Mrigashira", "Pushya", "Purva Phalguni", "Chitra", "Anuradha", "Purva Ashadha",
                   "Dhanishta", "Uttara Bhadrapada"],
        "Antya": ["Krittika", "Rohini", "Ashlesha", "Magha", "Swati", "Vishakha", "Uttara Ashadha", "Shravana", "Revati"]}
YONI = {"Horse": ["Ashwini", "Shatabhisha"], "Elephant": ["Bharani", "Revati"], "Sheep": ["Krittika", "Pushya"],
        "Serpent": ["Rohini", "Mrigashira"], "Dog": ["Ardra", "Mula"], "Cat": ["Punarvasu", "Ashlesha"],
        "Rat": ["Magha", "Purva Phalguni"], "Cow": ["Uttara Phalguni", "Uttara Bhadrapada"], "Buffalo": ["Hasta", "Swati"],
        "Tiger": ["Chitra", "Vishakha"], "Deer": ["Anuradha", "Jyeshtha"], "Monkey": ["Purva Ashadha", "Shravana"],
        "Mongoose": ["Uttara Ashadha"], "Lion": ["Dhanishta", "Purva Bhadrapada"]}
ENEMIES = [{"Cow", "Tiger"}, {"Elephant", "Lion"}, {"Horse", "Buffalo"}, {"Dog", "Deer"}, {"Serpent", "Mongoose"},
           {"Monkey", "Sheep"}, {"Cat", "Rat"}]


def group(table, star):
    return next(name for name, stars in table.items() if star in stars)


def pair(a, b):
    match = compare(chart_of(a), chart_of(b), EXAMPLES["M S Dhoni"].birth.local.date(), years=1)
    return match, {k.name: k for k in match.kootas}


def test_the_star_tables_are_complete():
    for table in (GANA, NADI, YONI):
        assert sorted(s for stars in table.values() for s in stars) == sorted(NAKSHATRAS)


@pytest.mark.parametrize("a", EXAMPLES)
def test_matching_scores_follow_the_tables(a):
    for b in EVERY - {a}:
        match, koota = pair(a, b)
        x, y = chart_of(a).planet("Moon"), chart_of(b).planet("Moon")
        where = (a, b)

        assert koota["Nadi"].score == (0 if group(NADI, x.nakshatra) == group(NADI, y.nakshatra) else 8), where
        ganas = {group(GANA, x.nakshatra), group(GANA, y.nakshatra)}
        assert koota["Gana"].score == (6 if len(ganas) == 1 else 5.5 if "Rakshasa" not in ganas
                                       else 1 if "Deva" in ganas else 0), where
        yonis = {group(YONI, x.nakshatra), group(YONI, y.nakshatra)}
        assert (koota["Yoni"].score == 4) == (len(yonis) == 1), where
        assert (koota["Yoni"].score == 0) == (yonis in ENEMIES), where
        # Moon signs 2/12, 5/9 or 6/8 apart lose all seven points
        assert koota["Bhakoot"].score == (0 if (x.sign - y.sign) % 12 in (1, 11, 4, 8, 5, 7) else 7), where
        # Three each way: bad when the count ends on the 3rd, 5th or 7th star of a group of nine
        i, j = NAKSHATRAS.index(x.nakshatra), NAKSHATRAS.index(y.nakshatra)
        good = sum(((end - start) % 27 + 1) % 9 not in (3, 5, 7) for start, end in ((i, j), (j, i)))
        assert koota["Tara"].score == 1.5 * good, where

        assert all(0 <= k.score <= k.maximum for k in match.kootas) and match.total == sum(k.score for k in match.kootas)
        assert any("same Nadi" in c for c in match.cautions) == (koota["Nadi"].score == 0), where
        dosha = [who in WHO_HAS["kuja"] for who in where]
        said = next((c for c in match.cautions if "Kuja" in c), "")
        assert said.startswith("Both" if all(dosha) else "Only the bride" if dosha[0] else "Only the groom"
                               if dosha[1] else "") and bool(said) == any(dosha), where


def test_one_match_worked_by_hand():
    # Bride's Moon: Uttara Ashadha in Makara. Groom's Moon: Revati in Meena.
    match, koota = pair("Indira Gandhi", "Rabindranath Tagore")
    assert {name: k.score for name, k in koota.items()} == {
        "Varna": 1,          # Vaishya and Brahmin
        "Vashya": 0.5,       # Chatushpada and Jala
        "Tara": 1.5,         # 7th star one way (bad), 22nd = 4th the other (good)
        "Yoni": 3,           # Mongoose and Elephant are not enemies
        "Graha Maitri": 3,   # Saturn and Jupiter are neutral to each other
        "Gana": 5.5,         # Manushya and Deva
        "Bhakoot": 7,        # 3rd and 11th from each other
        "Nadi": 0,           # both Antya
    }
    assert match.total == 21.5
