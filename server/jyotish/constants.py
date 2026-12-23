"""Fixed tables. References are to the Santhanam translation of BPHS (chapter.sloka)."""

from datetime import date

SIGNS = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya",
         "Tula", "Vrishchika", "Dhanus", "Makara", "Kumbha", "Meena"]
SIGNS_EN = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
            "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGN_LORDS = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
              "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]

SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
NINE = SEVEN + ["Rahu", "Ketu"]
NODES = ("Rahu", "Ketu")

NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
    "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta",
    "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati",
]
DASHA_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
DASHA_YEARS = {"Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7,
               "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17}
DAYS_PER_YEAR = 365.2425

EXALTATION = {"Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 3, "Venus": 11, "Saturn": 6}
OWN_SIGNS = {"Sun": [4], "Moon": [3], "Mars": [0, 7], "Mercury": [2, 5],
             "Jupiter": [8, 11], "Venus": [1, 6], "Saturn": [9, 10]}
# BPHS 3.51-54: (sign, from degree, to degree)
MOOLATRIKONA = {"Sun": (4, 0, 20), "Moon": (1, 3, 30), "Mars": (0, 0, 12), "Mercury": (5, 15, 20),
                "Jupiter": (8, 0, 10), "Venus": (6, 0, 15), "Saturn": (10, 0, 20)}
# BPHS 3.55 with the translator's table
FRIENDS = {
    "Sun": ["Moon", "Mars", "Jupiter"], "Moon": ["Sun", "Mercury"], "Mars": ["Sun", "Moon", "Jupiter"],
    "Mercury": ["Sun", "Venus"], "Jupiter": ["Sun", "Moon", "Mars"],
    "Venus": ["Mercury", "Saturn"], "Saturn": ["Mercury", "Venus"],
}
ENEMIES = {
    "Sun": ["Venus", "Saturn"], "Moon": [], "Mars": ["Mercury"], "Mercury": ["Moon"],
    "Jupiter": ["Mercury", "Venus"], "Venus": ["Sun", "Moon"], "Saturn": ["Sun", "Moon", "Mars"],
}
# BPHS vol. 1, p. 100: (direct, retrograde) degrees from the Sun
COMBUSTION = {"Moon": (12, 12), "Mars": (17, 8), "Mercury": (14, 12),
              "Jupiter": (11, 11), "Venus": (10, 8), "Saturn": (16, 16)}

DASHA_LEVELS = ("Mahadasha", "Antardasha", "Pratyantardasha")

# BPHS 72.3-6: a sign or house total above 30 is favourable and one below 25 weak
SAV_LOW, SAV_HIGH = 25, 30

# Limits of this app, not of any text. The web pages read them from /meta.
FIRST_DAY, LAST_DAY = date(1800, 1, 1), date(2399, 12, 31)
YEARS_AHEAD = 8  # how far the reading, transit windows and matching look

KENDRA = (1, 4, 7, 10)
TRIKONA = (1, 5, 9)
DUSTHANA = (6, 8, 12)
UPACHAYA = (3, 6, 10, 11)

# Extra full aspects besides the universal 7th (BPHS 26.2-5). The nodes' 5th/9th is a later convention.
SPECIAL_ASPECTS = {"Mars": (4, 8), "Jupiter": (5, 9), "Saturn": (3, 10), "Rahu": (5, 9), "Ketu": (5, 9)}

# Favourable places counted from each contributor (BPHS ch. 66)
ASHTAKAVARGA = {
    "Sun": {"Sun": [1,2,4,7,8,9,10,11], "Moon": [3,6,10,11], "Mars": [1,2,4,7,8,9,10,11], "Mercury": [3,5,6,9,10,11,12], "Jupiter": [5,6,9,11], "Venus": [6,7,12], "Saturn": [1,2,4,7,8,9,10,11], "Lagna": [3,4,6,10,11,12]},
    "Moon": {"Sun": [3,6,7,8,10,11], "Moon": [1,3,6,7,10,11], "Mars": [2,3,5,6,9,10,11], "Mercury": [1,3,4,5,7,8,10,11], "Jupiter": [1,4,7,8,10,11,12], "Venus": [3,4,5,7,9,10,11], "Saturn": [3,5,6,11], "Lagna": [3,6,10,11]},
    "Mars": {"Sun": [3,5,6,10,11], "Moon": [3,6,11], "Mars": [1,2,4,7,8,10,11], "Mercury": [3,5,6,11], "Jupiter": [6,10,11,12], "Venus": [6,8,11,12], "Saturn": [1,4,7,8,9,10,11], "Lagna": [1,3,6,10,11]},
    "Mercury": {"Sun": [5,6,9,11,12], "Moon": [2,4,6,8,10,11], "Mars": [1,2,4,7,8,9,10,11], "Mercury": [1,3,5,6,9,10,11,12], "Jupiter": [6,8,11,12], "Venus": [1,2,3,4,5,8,9,11], "Saturn": [1,2,4,7,8,9,10,11], "Lagna": [1,2,4,6,8,10,11]},
    "Jupiter": {"Sun": [1,2,3,4,7,8,9,10,11], "Moon": [2,5,7,9,11], "Mars": [1,2,4,7,8,10,11], "Mercury": [1,2,4,5,6,9,10,11], "Jupiter": [1,2,3,4,7,8,10,11], "Venus": [2,5,6,9,10,11], "Saturn": [3,5,6,12], "Lagna": [1,2,4,5,6,7,9,10,11]},
    "Venus": {"Sun": [8,11,12], "Moon": [1,2,3,4,5,8,9,11,12], "Mars": [3,5,6,9,11,12], "Mercury": [3,5,6,9,11], "Jupiter": [5,8,9,10,11], "Venus": [1,2,3,4,5,8,9,10,11], "Saturn": [3,4,5,8,9,10,11], "Lagna": [1,2,3,4,5,8,9,11]},
    "Saturn": {"Sun": [1,2,4,7,8,10,11], "Moon": [3,6,11], "Mars": [3,5,6,10,11,12], "Mercury": [6,8,9,10,11,12], "Jupiter": [5,6,11,12], "Venus": [6,11,12], "Saturn": [3,5,6,11], "Lagna": [1,3,4,6,10,11]},
}

KARAKAS = [("AK", "Atmakaraka", "self"), ("AmK", "Amatyakaraka", "career"), ("BK", "Bhratrikaraka", "siblings"),
           ("MK", "Matrikaraka", "mother"), ("PK", "Putrakaraka", "children"),
           ("GK", "Gnatikaraka", "rivals and kin"), ("DK", "Darakaraka", "partner")]


def house_from(sign: int, reference: int) -> int:
    """House number (1-12) of a sign counted from a reference sign."""
    return (sign - reference) % 12 + 1


def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def dms(degrees: float) -> str:
    tenths = min(round(degrees * 36000), (int(degrees) // 30 + 1) * 30 * 36000 - 1)  # never round into the next sign
    return f"{tenths // 36000:02d}°{tenths // 600 % 60:02d}'{tenths % 600 / 10:04.1f}\""
