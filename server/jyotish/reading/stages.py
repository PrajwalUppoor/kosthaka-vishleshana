"""Desa-Kala-Patra: the same house is told in words that fit the person's age.

The class notes ask every prediction to be fitted to place, time and person, and count age and life stage as part of time:
a combination "may give different results in childhood, adulthood, or old age". A chart shows only the age. Place and personal
situation are left to the reader, and the pages say so.
The rule is from the notes. The words for each stage, and the ages where stages change, are this app's own.
"""
import re
from datetime import date

from .vocabulary import HOUSES, TOPICS

TEEN, ADULT, ELDER = 12, 18, 60  # ages at which the words change
REF = "Desa-Kala-Patra, ICAS General Astrology notes, pages 40-41"
LATER = "This is about adult life."

# house: (title, what it covers, short name). A house that is missing keeps its adult words.
_CHILD = {
    2: ("Family and speech", "family, food, learning to speak well", "family"),
    4: ("Home and mother", "home, mother, feeling safe", "home"),
    5: ("Learning and play", "learning, play, imagination", "learning"),
    6: ("Health and effort", "health habits, small quarrels, trying again", "health"),
    7: ("Getting along with others", "playmates, sharing, outings", "getting along"),
    8: ("Change and worries", "sudden changes, fears, secrets", "change"),
    10: ("Tasks and recognition", "small duties, praise, respect for elders", "recognition"),
    11: ("Friends and wishes", "friends, older siblings, hopes", "friends"),
    12: ("Rest and distance", "sleep, time alone, distant places", "rest"),
}
_TEEN = {
    2: ("Family and speech", "family, speech, first savings", "family"),
    4: ("Home and mother", "home, mother, inner peace", "home"),
    5: ("Studies and creativity", "studies, judgement, creative work", "studies"),
    6: ("Effort and obstacles", "daily effort, health habits, rivals", "daily effort"),
    7: ("Cooperation", "close friends, teamwork, fairness", "cooperation"),
    8: ("Change and depth", "upheaval, inner change, curiosity", "change"),
    10: ("Goals and standing", "results, responsibility, first ambitions", "goals"),
    11: ("Friends and hopes", "friends, networks, ambitions", "friends"),
    12: ("Release and distance", "time alone, rest, distant places", "time alone"),
}
_ELDER = {
    2: ("Money and family", "savings, speech, what is passed on", "money"),
    5: ("Children and grandchildren", "children, grandchildren, teaching", "children"),
    6: ("Health and daily care", "health habits, service, daily routine", "health"),
    7: ("Partnership", "companionship, marriage, shared life", "partnership"),
    8: ("Change and depth", "change, inheritance, inner life", "change"),
    10: ("Standing and legacy", "reputation, guidance, work handed on", "standing"),
}

# Transit results printed for adults, told for a child or a teenager
_YOUNG_GISTS = (
    ("strain in marriage", "strain with companions"), ("happiness in marriage", "happiness with companions"),
    ("marital quarrels", "quarrels with companions"), ("trouble in relationships", "trouble with companions"),
    ("concern for children", "concern over studies"), ("distance from children", "distance from studies"),
    ("children, good judgement", "learning, good judgement"), ("career change", "a change of direction"),
)


def age(born: date, on: date) -> int:
    return on.year - born.year - ((on.month, on.day) < (born.month, born.day))


def house_words(house: int, years: int = ADULT) -> tuple[str, str, str]:
    """Title, what it covers and short name of a house at an age."""
    aged = _CHILD if years < TEEN else _TEEN if years < ADULT else {} if years < ELDER else _ELDER
    return aged.get(house) or (*HOUSES[house], TOPICS[house])


def topic(house: int, years: int = ADULT) -> str:
    return house_words(house, years)[2]


def aged_note(years: int) -> list[str]:
    """Evidence line for a statement whose words were fitted to an age."""
    return [] if ADULT <= years < ELDER else [f"Worded for age {max(years, 0)}, since the same period means different things at different ages ({REF})"]


def gist_for(text: str, years: int) -> str:
    if years < ADULT:
        for adult, young in _YOUNG_GISTS:
            text = re.sub(re.escape(adult), young, text)
    return text
