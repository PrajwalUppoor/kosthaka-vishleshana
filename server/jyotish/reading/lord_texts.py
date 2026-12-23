"""Lord of house N placed in house H: modern paraphrases of BPHS 24.1-144.

Sloka = 12 * (N - 1) + H. Each entry is a tone mark (+ supportive, ~ mixed, - challenging) and the text.
The verses speak of men of another age. These keep the theme and drop fixed verdicts on spouses, death and morals.
"""

_RAW = {
1: """+ Good vitality, courage and quick intelligence. The mind likes variety, so steadiness is a skill to build.
+ Gain, learning and good conduct come through one's own efforts, and family responsibility is taken seriously.
+ Courage, resourcefulness and respect. Success comes through initiative, siblings or communication.
+ Comfort from parents and home, with charm and strong ties to family and property.
~ Honour and influential favour, with a warm temper. Matters of children ask for patience.
- Energy goes into work, health habits and opposition. A benefic influence eases this considerably.
~ Life is strongly shaped by partnership, travel or public dealings, with a detached streak beneath.
~ Deep study and research ability. Health, temper and risk-taking need conscious care.
+ Fortune, eloquence and goodwill. Mentors, belief and family support carry the person forward.
+ Recognition through one's own work, with support from father figures and people in authority.
+ Steady gains, good character and a wide, useful circle of friends.
- Effort can scatter or go unrewarded unless benefics help. Work abroad, in seclusion or in service suits better.""",
2: """~ Wealth through one's own person and effort, with a risk of friction in the family over money.
+ Wealth and self-respect are marked. Pride and family expectations are the points to watch.
~ Enterprise and skill bring money when benefics help. Without them, careful spending is a strain.
+ Property, comfort and wealth of many kinds, more so if the lord is strong or joined by Jupiter.
+ A gift for earning that children or students may share. Intelligence turns into income.
~ Money comes through competition, service or problem-solving with benefic help, and leaks away without it.
~ Income links to partners, clients or healing work. Clear boundaries in relationships protect it.
~ Access to land or shared wealth, but less ease in married life and with elder siblings.
+ Diligence and skill bring wealth, with better health after childhood and an interest in sacred places.
+ Honour, learning and income through profession. Children may ask for extra attention.
+ Money grows through constant effort and networks, bringing a good name.
- Adventurous spending and dependence on others' resources. Saving needs a system.""",
3: """+ Self-made wealth, courage and practical intelligence more than formal learning.
- Enterprise may lag and comfort may win over effort. Avoid leaning on others' money.
+ Support from siblings, good spirits, wealth and courage.
~ Comfort, means and intelligence, with some tension between home life and personal drive.
~ Children and talents bring pleasure. A strong-willed partner or creative rivalry is possible.
~ Prosperity with strained ties to siblings, and warmth from the mother's side of the family.
~ Service to people in authority. Life tends to grow easier after a harder start.
- Income through serving others. Keep dealings transparent and avoid shortcuts.
~ Fortune improves through a partner and children, with some distance from the father.
+ Self-made success and many comforts. Choose colleagues with care.
+ Gains through trade and boldness, with intelligence that is practical rather than bookish.
~ Spending on doubtful causes and strain around the father, yet fortune can come through a partner.""",
4: """+ Learning, good character, vehicles, land and a mother's support.
+ Comfort, family life, honour and resources, with a shrewd and adventurous streak.
+ Courage, generosity, good health and wealth earned by one's own effort.
+ Position, property, skill and a contented home. One of the most settled placements.
+ Happiness, devotion, popularity and self-earned wealth.
- Less ease from home or mother, with quick anger and independence. Property papers need care.
~ High learning, and willingness to give up inheritance. Speaking before groups may take practice.
- Home comforts and parental support are interrupted. Building one's own stable base is the task.
+ Goodwill, faith, virtue and comfort of every kind.
+ Honour from authority, enjoyment of work and mastery over the senses.
~ Generous and helpful nature. Private worries, often about health, are better shared early.
- Home comforts are thin or far away, and inertia is the trap. A deliberate routine at home helps.""",
5: """~ Learning and joy in children, with a tendency to be guarded or calculating.
+ Many resources, family pride, affection for the partner and wide recognition.
~ Close to siblings and absorbed in one's own projects. Watch gossip and tight-fistedness.
+ Happiness, a mother's support, wealth and intelligence, with a talent for advising or teaching.
~ Loyal and principled among friends. Joy through children depends on benefic support.
- Differences with children or in creative work. Guiding other people's children can be meaningful.
+ Honour, faith, helpfulness and happiness through children and partnership.
- Less ease with children, and a sensitive chest and temper. Calm routines help.
+ Distinction, authorship and fame, and a shining place within the family.
+ A true Raja yoga: enjoyment, position and good reputation.
+ Learning, popularity, writing, skill and prosperity.
~ Some distance from one's own children, or bonds formed by care and adoption.""",
6: """~ Fame, courage and means, with sensitive health and friction among one's own people.
~ Boldness, standing, good speech and life in other places, focused on one's own work.
- Anger, discouragement and distance from siblings. Reliable help is hard to keep.
~ Intelligence and wealth, with less ease from the mother and a changeable, guarded mind.
~ Finances move up and down, and views differ with children and friends, though kindness remains.
~ At odds with relatives but friendly to outsiders. Means are moderate.
~ Reputation, courage and wealth, with marital ease reduced by disputes or overwork.
- Health and hostility need care. Keep clear of envy and of other people's affairs.
~ Work in materials, building or trade, with livelihood rising and falling.
~ Well known and a gifted speaker, happier away from home, and distant from the father.
~ Gains through competition or opponents, with courage and good character. Children bring some worry.
- Money goes on bad habits or conflict. Choose peace over rivalry.""",
7: """~ Skilful and drawn to company. Commitment and steadiness are the lessons.
~ Wealth through a partner and strong attractions, with a habit of putting things off.
~ Worry about children or siblings before matters settle. A daughter may be a special support.
~ A partner with a mind of their own. Truthful, intelligent and principled; look after the teeth.
+ Honour, good qualities, cheerfulness and prosperity.
- Partnership is tested by health, temper or conflict. Kind communication is essential.
+ Happiness through a partner, with courage, skill and intelligence.
- Married happiness is interrupted, and a partner's health or independence needs understanding.
~ Many contacts and many undertakings, with affection for the partner.
~ An independent partner. Faith, wealth and children are supported.
+ Wealth through a partner, and often daughters. Happiness with children is moderate.
- Expense, thrift and distance colour the partnership. Work with textiles is mentioned.""",
8: """- Physical comfort is reduced and doubt about faith is strong. Protect health and avoid injury.
- Modest means and lower stamina. Lost money is hard to recover, so avoid lending.
- Less support from siblings and helpers, and energy that needs discipline.
- Early strain around mother, home or property, and with friends. Trust is rebuilt slowly.
~ Long life and wealth, with few children and a mind that works at its own pace.
~ Success over opponents, with sensitive health in early years. Take care around water.
- More than one serious bond is possible, and business can suffer if malefics join.
~ Long life when the lord is strong. When weak, blame and secrecy are the pitfalls.
- Unconventional belief, and conflict over principles or property.
~ Distance from the father and breaks in career, which a benefic aspect largely removes.
~ Lean early years and happier later ones. Benefic company supports long life.
- Costly mistakes and drained energy. Restraint and rest protect well-being.""",
9: """+ Fortune, honour, learning, good looks and public respect.
+ Learning, popularity, wealth and happiness in the family.
+ Support from siblings, wealth, good character and charm.
+ Houses, vehicles, happiness and devotion to the mother.
+ Prosperity, children, courage, charity and respect for elders.
~ Modest fortune and trouble from rivals, with less help from the mother's side.
+ Happiness and fortune after marriage, with good character and fame.
- Luck feels delayed, and elder siblings offer less support. Effort has to replace chance.
+ Abundant fortune, good character, beauty and happiness through siblings.
+ High position or trusted office, good character and popularity.
+ Growing gains, devotion to elders and good works.
~ Money goes on good causes and guests. Fortune needs reserves behind it.""",
10: """+ Learning, fame and poetic ability. Health improves after childhood and wealth grows daily.
+ Wealth, honour, generosity and support from the father.
+ Support from siblings and colleagues, with courage, eloquence and truthfulness.
+ Happiness, care for the mother, vehicles, land and property.
+ Broad learning, cheerfulness, wealth and children.
- Skill without matching reward, rivals at work and distance from the father.
+ Happiness through a partner, with intelligence, eloquence and principle. Partnership helps career.
~ Work passes through breaks and changes, with long life. Avoid blaming others.
+ High standing for one's background, wealth and happiness through children.
+ Skill in every task, courage, truthfulness and respect for elders.
+ Wealth, happiness, good character and steady delight in work.
~ Expense through authority and worry about rivals, despite real skill.""",
11: """+ Sincerity, wealth, an even view, eloquence and constant gains.
+ Wealth and accomplishment of many kinds, generosity and happiness.
+ Skill in every task, wealth and support from siblings.
+ Gains from the mother's side, pilgrimage, and happiness through house and land.
+ Happy, educated children, faith and contentment.
- Health complaints, rivals and living away from home. Gains take hard work.
+ Gains through a partner's family. Generous, principled and guided by the partner.
~ Setbacks in undertakings, with long life. Diversify and avoid overreach.
+ Fortune, skill, truthfulness, honour and wealth.
+ Honour from authority, good character, faith and self-command.
+ Gain in every undertaking, with learning and happiness growing steadily.
~ Money goes on good causes and pleasures. Friendships reach across cultures.""",
12: """- Expense and low stamina, with trouble from congestion. Learning needs steady effort.
~ Spending on good causes, kind speech, faith and good qualities.
~ Less support from siblings, and a self-reliant, self-protective streak.
- Less ease from mother, house and vehicles, with small daily losses.
- Worry over children or study. Money goes on seeking answers.
- Anger and conflict with one's own people. Conflict costs more than it wins.
- Spending because of a partner, and less ease in marriage. Set shared budgets early.
+ Gains, pleasant speech and good qualities, with a middling span.
~ Focused on personal aims, with friction with elders and friends.
~ Expense through authority and only moderate support from the father.
~ Losses alternate with gains made through others. Upbringing may involve other families.
- Heavy expense, low physical ease and irritability. Quiet and retreat restore balance.""",
}

_TONES = {"+": "supportive", "~": "mixed", "-": "challenging"}
LORD_TEXTS = {(lord, house + 1): (_TONES[line[0]], line[2:].strip())
              for lord, block in _RAW.items() for house, line in enumerate(block.splitlines())}


def sloka(lord: int, house: int) -> str:
    return f"24.{12 * (lord - 1) + house}"
