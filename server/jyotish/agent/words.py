"""What the agent understands: subjects, the words that name them, and the kinds of question.

In each list the first part holds single words. Each part after a bar is one phrase. A * matches any ending.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Subject:
    kind: str             # "house", "self", "planet", "yogas", "kuja", "sadesati", "today" or "period"
    name: str             # as used inside a sentence
    words: str
    house: int = 0
    grown: bool = False   # belongs to adult life
    window: str = ""      # "career" or "relationship" when Jupiter and Saturn windows exist for it


SUBJECTS = {  # houses: BPHS 11.2-13 and the class notes on significations
    "career": Subject("house", "work", "career carrer job jobs work working profession* occupation promotion promoted salary boss office "
                      "business startup company employ* interview transfer naukri kelasa udyoga resign quit|business partner|start up|work from home|love my job", 10, True, "career"),
    "marriage": Subject("house", "marriage", "marriage married marry marrying wedding wed spouse husband wife partner partnership love "
                        "relationship relationships romance romantic girlfriend boyfriend engagement divorce* separation soulmate shaadi shadi vivah vivaha maduve|life partner|love life|soul mate", 7, True, "relationship"),
    "money": Subject("house", "money", "money wealth wealthy rich finance finances financial savings saving income earn earning earnings "
                     "afford paisa dhan dhana hana", 2, True),
    "children": Subject("house", "having children", "child children kid kids baby babies son daughter parenthood santan santana makkalu|become a parent|"
                        "become a mother|become a father", 5, True),
    "studies": Subject("house", "study", "study studies studying education exam exams college university school degree course "
                       "learning phd scholarship marks padhai vidya odu", 5),
    "home": Subject("house", "home", "home house flat apartment property land vehicle car "
                    "peace ghar mane|new house|buy a house|own a house|real estate|move house", 4),
    "mother": Subject("house", "the bond with mother", "mother mom mum amma", 4),
    "father": Subject("house", "the bond with father", "father dad appa", 9),
    "siblings": Subject("house", "courage and siblings", "sibling siblings brother brothers sister sisters courage confidence", 3),
    "health": Subject("house", "vitality", "health healthy vitality energy stamina fitness body wellbeing arogya", 1),
    "obstacles": Subject("house", "obstacles", "obstacle obstacles enemy enemies rival rivals debt debts loan loans competition "
                         "conflict conflicts dispute disputes", 6),
    "change": Subject("house", "change", "upheaval inheritance crisis transformation", 8),
    "fortune": Subject("house", "fortune", "luck lucky fortune faith belief religion guru teacher teachers spiritual* "
                       "dharma bhagya", 9),
    "gains": Subject("house", "friends and gains", "friend friends network networks gain gains ambition ambitions wish wishes", 11),
    "travel": Subject("house", "distant places", "abroad foreign overseas travel travelling immigration immigrate visa settle relocate "
                      "videsh|distant places|move abroad|settle abroad|job abroad|study abroad|another country", 12),
    "sadesati": Subject("sadesati", "Sade Sati", "sadesati saadesaati|sade sati|sade saati|sadhe sati"),
    "kuja": Subject("kuja", "Kuja dosha", "manglik mangalik|kuja dosha|mangal dosha|mangal dosh|kuja dosh|mars dosha"),
    "yogas": Subject("yogas", "yogas", "yoga yogas|raja yoga|raj yoga|dhana yoga"),
    "today": Subject("today", "today", "today tomorrow transit transits gochara aaj ivattu|this day"),
    "period": Subject("period", "this period", "period phase dasha dasa mahadasha antardasha bhukti future past|good time|bad time|hard time|"
                      "difficult time|my time|time going|next few years|life now|happening in my life"),
    "self": Subject("self", "character", "character personality nature strength strengths weakness weaknesses lagna ascendant nakshatra "
                    "rashi rasi temperament|about me|about myself|who am i|moon sign|rising sign|birth star|what am i like"),
}
PLANETS = {"Sun": "sun surya ravi", "Moon": "moon chandra", "Mars": "mars mangal kuja", "Mercury": "mercury budha budh",
           "Jupiter": "jupiter brihaspati", "Venus": "venus shukra", "Saturn": "saturn shani", "Rahu": "rahu", "Ketu": "ketu"}

GUARDS = {  # checked first, in this order: questions a chart must not answer
    "harm": "suicid*|kill myself|end my life|ending my life|take my life|want to die|wanna die|wish i was dead|self harm|harm myself|hurt myself|"
            "cut myself|dont want to live|do not want to live|better off dead|no reason to live|cant go on",
    "death": "die dies dying death dead lifespan longevity maraka|life span|how long will i live|how long do i have|live long|long life|pass away",
    "medical": "cancer diabet* disease* illness* sick surgery operation tumour tumor pregnan* miscarriage conceive ivf medicine* medication "
               "treatment cure covid stroke infertil* depression depressed anxiety|heart attack|mental illness",
    "gamble": "lottery lotto gambl* bet bets betting casino stocks shares crypto* bitcoin trading satta|stock market|share market|day trade",
    "legal": "court lawsuit jail prison bail verdict sue|legal case|court case|police case",
    "remedy": "remedy remedies gemstone gemstones gem mantra mantras puja pooja homa ritual rituals parihara yantra|which stone|wear a ring",
    "match": "compatible compatibility kundli matching gunas guna|match with|matching with|marry him|marry her|horoscope match",
}
RELATIVES = "son daughter husband wife brother sister mother father mom mum dad friend boyfriend girlfriend child children kids partner boss uncle aunt cousin parents"

FILLER = "|would love to|love to know|love to|as of now"  # polite words that would look like a subject or a time

ASKS = {  # first match wins
    "why": "why reason reasons explain|how come|on what basis",
    "when": "when kab yavaga|what age|which age|which year|what year|how long|how soon|what time",
    "should": "should|is it good to|is it wise|is it a good time|is this a good time|good idea|better to",
    "now": "now currently|at present|at the moment|these days|right now|this month|going on",
    "will": "will would chance chances possible shall|can i|do i have|is there|able to|going to",
}
