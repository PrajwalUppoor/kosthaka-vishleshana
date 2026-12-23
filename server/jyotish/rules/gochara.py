"""Rules for judging transits (gochara), from P.V.R. Narasimha Rao, Vedic Astrology: An Integrated Approach, ch. 25-26."""
from ..calc.chart import Chart
from ..constants import ASHTAKAVARGA, house_from

G, B = True, False
# Tables 53-59: for each house from the birth Moon, whether the place is good and what it is linked with.
# The book's harsher words are softened to tendencies.
FROM_MOON: dict[str, list[tuple[bool, str]]] = {
    "Sun": [(B, "spending, travel and discomfort"), (B, "unease and worry"), (G, "gains, vitality and success"),
            (B, "tension at home and a dented reputation"), (B, "low energy and wariness of rivals"),
            (G, "success over rivals and vitality"), (B, "travel and tiredness"), (B, "low energy and strain in marriage"),
            (B, "worry and obstacles"), (G, "success, honour and gains"), (G, "prosperity, honour and vitality"),
            (B, "expense and losses")],
    "Moon": [(G, "comfort and good spirits"), (B, "obstacles and losses"), (G, "gains and happiness"),
             (B, "restlessness and distrust"), (B, "disappointment and low mood"), (G, "happiness, wellbeing and money"),
             (G, "respect and gains"), (B, "tension and worry"), (B, "an uneasy mind"),
             (G, "success, gains and authority"), (G, "prosperity and comfort"), (B, "expense and low mood")],
    "Mars": [(B, "trouble and physical strain"), (B, "quarrels, losses and haste"), (G, "gains, influence and money"),
             (B, "physical strain and unrest at home"), (B, "trouble from rivals and concern for children"),
             (G, "success over rivals and wellbeing"), (B, "quarrels and strain in marriage"),
             (B, "worry, losses and a dented reputation"), (B, "losses, slights and low energy"),
             (B, "a change of place, sometimes with unexpected money"), (G, "authority, gains and a good name"),
             (B, "expense and quarrels at home")],
    "Mercury": [(B, "quarrels, losses and poor advice"), (G, "success and money"),
                (B, "wandering, losses and trouble with authority"), (G, "family prosperity and gains"),
                (B, "quarrels at home"), (G, "renown and success"), (B, "quarrels and an unsettled mind"),
                (G, "happiness, gains and success"), (B, "worry and obstacles"),
                (G, "money, success and harmony at home"), (G, "happiness and money"),
                (B, "losses, low energy and discord at home")],
    "Jupiter": [(B, "expense, doubt and wandering"), (G, "happiness, success and harmony at home"),
                (B, "obstacles, travel and a shaky position"), (B, "trouble, setbacks and losses"),
                (G, "children, good judgement and prosperity"), (B, "worry and rivals"),
                (G, "wellbeing, happiness and closeness"), (B, "low energy, restriction and sadness"),
                (G, "success, money and faith"), (B, "strain on position, money and energy"),
                (G, "recovery of position and happiness"), (B, "missteps and sadness")],
    "Venus": [(G, "comfort, pleasure and good spirits"), (G, "money, fortune and affection"),
              (G, "respect, money and good spirits"), (G, "prosperity and comfort"), (G, "influence and a good name"),
              (B, "quarrels and a dented reputation"), (B, "embarrassment and trouble"),
              (B, "worry and trouble in relationships"), (G, "fortune, luxury and happiness in marriage"),
              (B, "unpleasant events, though also good deeds"), (G, "gains, happiness and comfort"),
              (B, "new friends, money and pleasure")],
    "Saturn": [(B, "worry, restriction and distant travel"), (B, "tiredness, discomfort and unhappiness"),
               (G, "money, wellbeing and all-round success"), (B, "physical strain and distance from family"),
               (B, "unease, quarrels and distance from children"), (G, "freedom from rivals and success"),
               (B, "wandering, marital quarrels and trouble with authority"), (B, "hardship and loss of balance"),
               (B, "hardship and loss of standing"), (B, "career change, expense and slackness"),
               (G, "money, success and gains"), (B, "sadness, losses and frustration")],
}
FROM_MOON["Rahu"], FROM_MOON["Ketu"] = FROM_MOON["Saturn"], FROM_MOON["Mars"]  # note under table 59
UNDECIDED = {("Venus", 8), ("Venus", 12)}  # bad in table 58, auspicious in table 63

# Table 63: good house from the birth Moon -> the house from which another planet obstructs it
VEDHA = {
    "Sun": {3: 9, 6: 12, 10: 4, 11: 5}, "Moon": {1: 5, 3: 9, 6: 12, 7: 2, 10: 4, 11: 8},
    "Mars": {3: 12, 6: 9, 11: 5}, "Mercury": {2: 5, 4: 3, 6: 9, 8: 1, 10: 8, 11: 12},
    "Jupiter": {2: 12, 5: 4, 7: 3, 9: 10, 11: 8},
    "Venus": {1: 8, 2: 7, 3: 1, 4: 10, 5: 9, 8: 5, 9: 11, 11: 6, 12: 3}, "Saturn": {3: 12, 6: 9, 11: 5},
}
_EXEMPT = ({"Sun", "Saturn"}, {"Moon", "Mercury"})

# Table 64, by (count - 1) % 9; None is mixed
_TARAS = [("Janma", None), ("Sampat", G), ("Vipat", B), ("Kshema", G), ("Pratyak", B), ("Sadhana", G),
          ("Naidhana", B), ("Mitra", G), ("Parama Mitra", G)]
# Section 26.7: stars counted inclusively, forwards or backwards
_LATTA = {"Sun": 12, "Mars": 3, "Jupiter": 6, "Saturn": 8, "Moon": -22, "Mercury": -7, "Venus": -5, "Rahu": -9}
_KAKSHYAS = ("Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon", "Lagna")  # table 60, 3°45' each


def murthi(house: int) -> tuple[str, bool]:
    """Form of a transit, by the Moon's house from the birth Moon when the planet entered its sign (table 62)."""
    if house in (1, 6, 11):
        return "gold", G
    if house in (2, 5, 9):
        return "silver", G
    return ("copper", B) if house in (3, 7, 10) else ("iron", B)


def tara(birth_star: int, star: int) -> tuple[int, str, bool | None]:
    count = (star - birth_star) % 27 + 1
    return (count, *_TARAS[(count - 1) % 9])


def latta(planet: str, star: int) -> int | None:
    """The star this planet kicks from where it stands, if the book gives it one."""
    steps = _LATTA.get(planet)
    if steps is None:
        return None
    return (star + steps - 1 if steps > 0 else star + steps + 1) % 27


def obstructors(planet: str, houses: dict[str, int]) -> list[str]:
    """Planets causing vedha on a good transit. `houses` are counted from the birth Moon."""
    point = VEDHA.get(planet, {}).get(houses[planet])
    return [other for other, house in houses.items()
            if house == point and other != planet and {planet, other} not in _EXEMPT]


def kakshya_lord(degree: float) -> str:
    return _KAKSHYAS[int(degree / 3.75)]


def supported_kakshya(chart: Chart, planet: str, longitude: float) -> bool:
    """Whether the lord of the eighth-part this planet crosses gives it an Ashtakavarga point there."""
    lord = kakshya_lord(longitude % 30)
    base = chart.lagna.sign if lord == "Lagna" else chart.planet(lord).sign
    return house_from(int(longitude // 30), base) in ASHTAKAVARGA[planet][lord]
