"""Detailed answers, written one part at a time.

The model was trained on one-paragraph answers and stops there, whatever the prompt asks.
Asking for What, Why, How and Results separately gives a full answer.
"""
import re
from typing import Dict, List, NamedTuple, Optional

from app.rag.pipeline import SYSTEM_PROMPT, tokenize


class Section(NamedTuple):
    heading: str
    task: str    # what the model must write
    search: str  # words added to the question to find passages for this part


PERSON = [
    Section("Who", "Say who this person was, when they lived and what they are known for.", ""),
    Section("Early life and rise", "Explain their family, early life and how they rose to prominence.", "early life family rise to power"),
    Section("What they did", "Describe their main actions, events, wars, works or reforms in time order, with dates and places.", "achievements campaigns reforms"),
    Section("Why they matter", "Explain their last years, death, legacy and importance.", "death legacy importance"),
]
TOPIC = [
    Section("What", "Say what it was, with when, where and who was involved.", ""),
    Section("Why", "Explain the background and the causes: why it happened or was needed.", "causes background reasons"),
    Section("How", "Explain step by step how it happened or worked, with dates, people and places.", "events course leaders"),
    Section("Results", "Explain the results, the effects and why it matters in Indian history.", "results consequences significance"),
]
CAUSE = [
    Section("In short", "Give the direct answer in three or four sentences.", ""),
    Section("Main causes", "Explain each cause separately, one after the other, with examples.", "causes grievances reasons"),
    Section("What happened", "Describe the events in time order, with dates, people and places. Do not explain the causes again.", "events course outbreak"),
    Section("Results", "Explain the results, the effects and why it matters in Indian history. Do not explain the causes again.", "results consequences significance"),
]
# Questions with one short answer: no parts needed.
FACT = re.compile(r"^(when|where|which|whose|whom|how (many|much|long|old)|in which|on which|at which|name\b|who (was|is) the\b|who (?!was\b|is\b|were\b|are\b))", re.I)
PERSON_QUESTION = re.compile(r"^who (was|is)\b", re.I)


CAUSE_QUESTION = re.compile(r"^(why\b|what (caused|led to|were the (causes|reasons)|was the (cause|reason)))", re.I)


def plan(question: str, detailed: bool = False) -> List[Section]:
    """The parts to write for a question. Empty means one short answer is enough."""
    question = question.strip()
    if FACT.match(question) and not detailed:
        return []
    if PERSON_QUESTION.match(question):
        return PERSON
    return CAUSE if CAUSE_QUESTION.match(question) else TOPIC


def section_message(section: Section, question: str, passages: List[Dict], first: bool) -> Dict[str, str]:
    """Ask for one part. Earlier parts stay in the chat, so the model can avoid repeating them."""
    context = "\n\n".join(f"{p['title']} - {p['section']}\n{p['text']}" for p in passages)
    parts = [f"{'Context' if first else 'More context'}:\n{context}"] if passages else []
    parts.append(
        f"Question: {question}\n\nWrite only the \"{section.heading}\" part of a detailed answer. {section.task}\n"
        "Write one or two full paragraphs with every relevant name, date and place. Take facts only from the context "
        "given so far, not from memory. State family relations exactly as the context gives them."
        + ("" if first else " Do not repeat facts you have already written.")
        + " Do not write a heading and do not mention the context."
    )
    return {"role": "user", "content": "\n\n".join(parts)}


def section_passages(pipeline, question: str, sections: List[Section], history: Optional[List[Dict]] = None) -> List[List[Dict]]:
    """Passages for each part. No passage is given twice.

    Later parts search only the articles the first part found: a free search for "early life of
    Chandragupta Maurya" also returns Chandragupta II, and the model mixes the two up.
    """
    used, out, titles = set(), [], None
    for n, section in enumerate(sections):
        found = pipeline.retrieve(f"{question} {section.search}".strip(), history, k=5 if n == 0 else 4, **({} if n == 0 else {"candidates": 14, "titles": titles}))
        if n == 0:
            if not found:
                return [[]]
            if sections is PERSON:  # one person, one article
                found = [p for p in found if p["title"] == found[0]["title"]]
            titles = {p["title"] for p in found}
        fresh = [p for p in found if p["text"] not in used][: 5 if n == 0 else 3]
        if n and not fresh and sections is not PERSON:  # look wider, but only accept clear matches
            wider = pipeline.retrieve(f"{question} {section.search}", history, k=3, candidates=14)
            fresh = [p for p in wider if p["text"] not in used and p["score"] >= 3]
        used.update(p["text"] for p in fresh)
        out.append(fresh)
    return out


def _words(sentence: str) -> set:
    return set(tokenize(sentence))


class Repeats:
    """Finds sentences that say again what an earlier part already said."""

    def __init__(self):
        self.earlier: List[set] = []

    def seen(self, sentence: str) -> bool:
        words = _words(sentence)
        return len(words) >= 5 and any(len(words & e) >= 0.7 * len(words) for e in self.earlier)

    def add(self, text: str) -> None:
        self.earlier += [w for w in map(_words, SENTENCE_END.split(text)) if len(w) >= 5]


SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'“‘])")


def start(history: Optional[List[Dict]] = None) -> List[Dict[str, str]]:
    return [{"role": "system", "content": SYSTEM_PROMPT}, *(history or [])]
