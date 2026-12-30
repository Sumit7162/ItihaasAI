"""Measure how often each search method finds a passage containing the known answer."""
import re, sys, time, unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.rag.pipeline import rag_pipeline as rag

# question, article(s) that should answer it, pattern the passage must contain
QUESTIONS = [
    ("Who founded the Maurya Empire?", "Maurya", r"chandragupta"),
    ("When did the Kalinga War take place?", "Kalinga|Ashoka|Maurya", r"26[0-3]"),
    ("Who was the Greek ambassador at the court of Chandragupta Maurya?", "Megasthenes|Indica|Chandragupta|Maurya|Pataliputra", r"megasthenes"),
    ("Who fought the First Battle of Panipat and in which year?", "Panipat|Babur|Lodi|Mughal", r"1526"),
    ("Who won the Second Battle of Panipat in 1556?", "Panipat|Akbar|Hemu|Mughal", r"hemu"),
    ("Who defeated the Marathas in the Third Battle of Panipat?", "Panipat|Maratha|Balaji", r"abdali|durrani"),
    ("Who founded the Vijayanagara Empire?", "Vijayanagara|Harihara|Bukka|Hampi", r"harihara"),
    ("Which battle in 1565 led to the decline of Vijayanagara?", "Talikota|Vijayanagara|Hampi|Deccan", r"talikota"),
    ("Who built the Brihadisvara Temple at Thanjavur?", "Brihadisvara|Rajaraja|Chola", r"rajaraja"),
    ("Which Chola king led a naval expedition against Srivijaya?", "Rajendra|Chola", r"rajendra"),
    ("How many forts did Shivaji surrender in the Treaty of Purandar?", "Purandar|Shivaji|Maratha", r"\b23\b|twenty[- ]three"),
    ("When and where was Shivaji crowned?", "Shivaji|Maratha", r"raigad"),
    ("What was the Ashta Pradhan?", "Ashta|Shivaji|Maratha", r"council|eight"),
    ("Who killed Afzal Khan?", "Afzal|Shivaji|Pratapgad", r"shivaji"),
    ("Who won the Battle of Plassey in 1757?", "Plassey|Clive|Siraj|East India|Mir Jafar", r"clive|east india company"),
    ("Who betrayed Siraj ud-Daulah at Plassey?", "Plassey|Siraj|Mir Jafar|Clive", r"jafar"),
    ("What did the East India Company gain from the Treaty of Allahabad in 1765?", "Allahabad|Buxar|Company|Clive|Bengal", r"diwani|collect"),
    ("Who introduced the Permanent Settlement in Bengal?", "Permanent|Cornwallis|Company", r"cornwallis"),
    ("Which governor general used the doctrine of lapse?", "lapse|Dalhousie", r"dalhousie"),
    ("Where did the Revolt of 1857 begin?", "1857|Mangal|Company", r"meerut"),
    ("Why did the greased cartridges anger sepoys in 1857?", "1857|Mangal", r"cow|pig|tallow|lard|beef"),
    ("Who was the last Mughal emperor?", "Zafar|Mughal|1857", r"zafar|bahadur shah ii"),
    ("Who ordered the firing at Jallianwala Bagh?", "Jallianwala|Udham|Rowlatt", r"dyer"),
    ("Why did Gandhi call off the Non-Cooperation Movement?", "Non-coop|Chauri|Gandhi", r"chauri"),
    ("Where did the Salt March end?", "Salt|Gandhi|Civil|disobedience", r"dandi"),
    ("Who founded the Indian National Army before Bose took over?", "National Army|Bose|Azad", r"mohan singh"),
    ("Who drew the border between India and Pakistan in 1947?", "Radcliffe|Partition|Independence", r"radcliffe"),
    ("Who integrated the princely states into India?", "Integration|Patel|Princely", r"patel"),
    ("Who chaired the drafting committee of the Constitution?", "Constitu|Ambedkar", r"ambedkar"),
    ("Who assassinated Mahatma Gandhi?", "Gandhi", r"godse"),
    ("Who wrote the Rajatarangini?", "Kalhana|Rajatarangini|Karkota", r"kalhana"),
    ("Who was the court poet of Harsha who wrote Harshacharita?", "Bana|Harsha|Pushyabhuti", r"bana"),
    ("Which Chalukya king defeated Harsha?", "Pulakeshin|Harsha|Chalukya", r"pulake"),
    ("Who was the first woman ruler of Delhi?", "Razia|Raziya|Delhi|Mamluk", r"razia|raziyya|raziya"),
    ("Why did Muhammad bin Tughluq move his capital to Daulatabad?", "Tughlu|Delhi|Daulatabad", r"daulatabad"),
    ("What was Din-i Ilahi?", "Din|Akbar", r"akbar"),
    ("What was the mansabdari system?", "Mansab|Akbar|Mughal", r"rank|zat|sawar"),
    ("Who founded the Khalsa and when?", "Khalsa|Gobind|Sikh", r"1699"),
    ("Which Ahom general defeated the Mughals at Saraighat?", "Lachit|Saraighat|Ahom", r"lachit"),
    ("Who opened the first school for girls in Pune with Jyotirao Phule?", "Phule|Savitribai", r"savitribai"),
    ("Where is the Great Bath located?", "Mohenjo|Indus", r"mohenjo"),
    ("Which Indus Valley site had a dockyard?", "Lothal|Indus", r"lothal"),
    ("Who was the most famous ruler of the Kushan Empire?", "Kushan|Kanishka", r"kanishka"),
    ("Who wrote the Allahabad pillar inscription praising Samudragupta?", "Allahabad|Samudragupta|Gupta", r"harish?ena"),
    ("Who was the Chinese pilgrim who visited during Harsha's reign?", "Xuanzang|Harsha|Nalanda|Pushyabhuti", r"xuanzang"),
]
OFF_TOPIC = ["How do I bake a chocolate cake?", "Who won the 2022 FIFA World Cup?", "Write Python code to sort a list",
             "What is the capital of Australia?", "How do I reset my phone?"]
FOLLOW = [("Tell me about Ashoka", "What did his edicts say?", "Ashoka"),
          ("Who was Shivaji?", "When was he crowned?", "Shivaji|Maratha"),
          ("What was the Quit India Movement?", "Who started it?", "Quit|Gandhi"),
          ("Tell me about Tipu Sultan", "How did he die?", "Tipu|Mysore")]


def plain(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()


def main():
    rag.initialize()
    print(f"{rag.index.ntotal} passages, {len(QUESTIONS)} questions")
    k = 4
    methods = {
        "meaning only": lambda q: [rag.chunks[i] for i in rag._by_meaning(q, k)],
        "words only": lambda q: [rag.chunks[i] for i in rag._by_words(q, k)],
        "hybrid": lambda q: [rag.chunks[i] for i in rag._hybrid(q, 24)[:k]],
        "hybrid + rerank": lambda q: rag.retrieve(q, k=k),
    }
    for name, search in methods.items():
        search("warm up")
        start, first, top, missed = time.time(), 0, 0, []
        for q, article, answer in QUESTIONS:
            good = [bool(re.search(article, c["title"], re.I) and re.search(answer, plain(c["title"] + " " + c["text"])))
                    for c in search(q)]
            first += bool(good and good[0])
            top += any(good)
            if not any(good):
                missed.append(q)
        n = len(QUESTIONS)
        print(f"{name:16} best passage right {first}/{n}  in top {k} {top}/{n}  {(time.time() - start) / n:.2f}s each")
    print("missed by hybrid + rerank:", *missed, sep="\n  ")
    print("off-topic questions, best score:")
    for q in OFF_TOPIC:
        print("  ", [round(c["score"], 1) for c in rag.retrieve(q)] or "nothing returned", q)
    low = sorted((round((rag.retrieve(q) or [{"score": -99}])[0]["score"], 1), q) for q, _, _ in QUESTIONS)[:5]
    print("lowest scoring real questions:", low)
    for a, b, article in FOLLOW:
        got = rag.retrieve(b, [{"role": "user", "content": a}, {"role": "assistant", "content": "..."}])
        print("follow-up", bool(got and re.search(article, got[0]["title"], re.I)), b, "->", [c["title"] for c in got])


if __name__ == "__main__":
    main()
