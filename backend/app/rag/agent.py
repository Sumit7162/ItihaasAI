"""Decides what a message needs before anything is searched.

- small talk ("hii", "thank you")            -> a ready reply, no search and no GPU
- about the last answer ("in one word")      -> the last question again, in the new style
- anything else                              -> a question to search for

Plain rules on purpose: a 3B model makes these choices less reliably, and rules cost nothing.
"""
import re
from typing import Dict, List, NamedTuple, Optional


class Decision(NamedTuple):
    question: str = ""  # what to answer
    style: str = ""     # a key of STYLES, "detail", or "" for the default
    reply: str = ""     # set for small talk: send this and stop


STYLES = {
    "word": "Answer in one word, or at most four words. Do not repeat words from the question: if it asks what something was, say what kind of thing it was. Write nothing else.",
    "line": "Answer in exactly one sentence.",
    "short": "Answer in two or three short sentences.",
    "points": "Answer as 5 to 8 short bullet points, one fact in each.",
    "simple": "Answer in very simple words that a 10 year old can understand, in one or two short paragraphs.",
}
STYLE_WORDS = [
    ("detail", r"\b(?:(?:in|with|full|more|give|complete)\s+)*(?:full|more|complete|large|big|long)?\s*(?:details?|detailed|depth|longer|elaborate|large answer|long answer|big answer|tell me more|explain more|more information|more info)\b"),
    ("word", r"\b(?:in\s+)?(?:just\s+|only\s+)?(?:one|1|single|a)\s+word\b"),
    ("line", r"\b(?:in\s+)?(?:just\s+|only\s+)?(?:one|1|single|a)\s+(?:line|sentence)\b"),
    ("points", r"\b(?:in\s+|as\s+)?(?:bullet\s*points?|points|bullets)\b"),
    ("simple", r"\b(?:in\s+)?(?:very\s+)?(?:simple|easy|simpler|easier)\s+(?:words?|language|english|way|terms)\b|\bsimplify\b"),
    ("short", r"\b(?:in\s+(?:short|brief)|briefly|short(?:er)?\s+answer|small(?:er)?\s+answer|make it short(?:er)?|shorter|summar(?:y|ise|ize)|short summary)\b"),
]
FILLER = set("a again and answer as can could do explain for full give i in is it just know like make me my need now of ok okay on "
             "only please pls previous reply response same say tell that the them this to want what why how when who where with "
             "write you your above last long more about para paragraph paragraphs one".split())

GREETING = r"(?:h+i+|h+e+y+|h+e+l+o+|hello+|yo|hola|namaste|namaskar|namaskaram|salaam|salam|ram ram|good (?:morning|afternoon|evening|night))"
NAME = r"(?:\s+(?:there|bro|bhai|sir|madam|dear|friend|ji|everyone|ai|ithaas\w*|bot))*"
SMALL_TALK = [
    (rf"(?:{GREETING}{NAME}\s*)+", "Hello! I can help you with Indian history. Ask me about a person, a battle, an empire or a movement, "
     "for example \"Who was Shivaji?\" or \"Why did the Revolt of 1857 fail?\""),
    (rf"(?:{GREETING}{NAME}\s*)?(?:how are (?:you|u)(?: doing)?|how r u|how do you do|what'?s up|sup|kaise ho|kya haal(?: hai| he)?|kese ho)(?: today)?{NAME}",
     "I'm doing well, thank you! What would you like to know about Indian history?"),
    (r"(?:ok(?:ay)?\s+)?(?:thanks?(?: you| u)?|thank(?:s)? (?:a lot|you so much|you very much)|thx|ty|dhanyavaad|dhanyawad|shukriya)(?: so much| very much| a lot)?" + NAME,
     "You're welcome! Ask me anything else about Indian history."),
    (r"(?:ok(?:ay)?|k|hmm+|nice|great|good|cool|super|wow|awesome|very good|good job|well done|got it|i see|yes|no|acha|accha|theek hai|thik hai)" + NAME,
     "Good! Would you like to know more about this, or ask about something else in Indian history?"),
    (r"(?:good\s*)?(?:bye+|goodbye|see (?:you|u|ya)(?: later)?|good night|alvida)" + NAME, "Goodbye! Come back any time you want to explore Indian history."),
    (r"(?:who|what) (?:are|r) (?:you|u)|(?:what(?:'?s| is) )?your name|tell me about yourself|introduce yourself|who (?:made|created|built) (?:you|u)|(?:are|r) (?:you|u) (?:an? )?(?:ai|bot|robot|human)",
     "I'm IthaasAI, a chatbot for Indian history. I search a library of Wikipedia articles and write answers from what I find, "
     "with links to the sources. I can make mistakes, so please check them."),
    (r"(?:help|help me|what (?:can|do) (?:you|u) do|how (?:can|do) (?:you|u) (?:help|work)(?: me)?|how to use(?: this| it)?)",
     "Ask me about Indian history, from the Indus Valley to modern India. You can also say \"in one word\", \"in short\", "
     "\"in points\", \"in simple words\" or \"in detail\" to change my last answer."),
]


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s']", " ", text.lower())).strip()


def small_talk(message: str) -> str:
    text = _clean(message)
    return next((reply for pattern, reply in SMALL_TALK if re.fullmatch(pattern, text)), "")


def find_style(message: str) -> str:
    text = _clean(message)
    return next((name for name, pattern in STYLE_WORDS if re.search(pattern, text)), "")


def _only_about_last_answer(message: str) -> bool:
    text = _clean(message)
    if not find_style(message) and not re.search(r"\b(again|repeat)\b", text):
        return False
    for _, pattern in STYLE_WORDS:
        text = re.sub(pattern, " ", text)
    return all(word in FILLER or word == "repeat" for word in text.split())


def decide(message: str, history: Optional[List[Dict[str, str]]] = None) -> Decision:
    reply = small_talk(message)
    if reply:
        return Decision(reply=reply)
    style = find_style(message)
    if _only_about_last_answer(message):
        asked = [m["content"] for m in history or [] if m["role"] == "user"]
        for earlier in reversed(asked):
            if not small_talk(earlier) and not _only_about_last_answer(earlier):
                return Decision(question=earlier, style=style or find_style(earlier))
        return Decision(reply="Which topic do you mean? Ask me a question about Indian history first, and then I can change the answer.")
    return Decision(question=message.strip(), style=style)
