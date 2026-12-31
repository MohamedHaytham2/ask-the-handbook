"""Retrieval for the handbook chat: BM25, sentence picking, follow-up handling."""

import math
import re

import corpus

STOP = set("""a an the is are was were be been being do does did of to in on at for with and or
if it its this that these those i you we they he she my your our their as by from not no
can could should would will shall may might must about into over under than then there here
what which who whom whose when where why how""".split())

WORD = re.compile(r"[a-z0-9]+")


def stem(word):
    for suffix in ("ing", "ed", "es", "s"):
        if len(word) > 4 and word.endswith(suffix):
            return word[:-len(suffix)]
    return word


def tokens(text):
    return [stem(w) for w in WORD.findall(text.lower()) if w not in STOP and len(w) > 1]


class Index:
    def __init__(self, docs):
        self.docs = docs
        # The title is repeated so a match there counts for more than a match in
        # the body, which is what stops a general entry beating a specific one.
        self.docs_tokens = [tokens(d["title"] + " " + d["title"] + " " + d["text"]) for d in docs]
        self.n = len(docs)
        self.avg = sum(len(t) for t in self.docs_tokens) / max(1, self.n)
        self.freq = []
        df = {}
        for toks in self.docs_tokens:
            f = {}
            for w in toks:
                f[w] = f.get(w, 0) + 1
            self.freq.append(f)
            for w in f:
                df[w] = df.get(w, 0) + 1
        self.df = df

    def idf(self, word):
        n = self.df.get(word, 0)
        return math.log(1 + (self.n - n + 0.5) / (n + 0.5))

    def score(self, query_tokens, k1=1.4, b=0.75):
        out = []
        for i, f in enumerate(self.freq):
            s = 0.0
            dl = sum(f.values())
            for w in query_tokens:
                if w not in f:
                    continue
                idf = self.idf(w)
                tf = f[w]
                s += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * dl / self.avg))
            out.append(s)
        return out

    def search(self, query, limit=3):
        q = tokens(query)
        if not q:
            return []
        scores = self.score(q)
        order = sorted(range(self.n), key=lambda i: -scores[i])[:limit]
        return [{"doc": self.docs[i], "score": round(scores[i], 3)} for i in order if scores[i] > 0]


# The handbook is written in English. An Arabic question is mapped onto the
# English words it is asking about before scoring, so the same entries answer it.
GLOSS = {
    "اشتراك": "pass", "الاشتراك": "pass", "شهري": "monthly", "سنوي": "annual",
    "طالب": "student", "طلبة": "student", "سعر": "cost", "بكم": "cost", "تكلفة": "cost",
    "حوض": "dock", "الحوض": "dock", "حواض": "dock", "مليان": "full", "فاضي": "free",
    "دراجة": "bike", "دراجات": "bike", "عجلة": "bike", "رصيف": "pavement",
    "طريق": "road", "شارع": "road", "قاعدة": "rule", "قواعد": "rules", "قانون": "rule",
    "خوذة": "helmet", "ليل": "night", "ضوء": "light", "أضواء": "lights",
    "تأمين": "deposit", "عربون": "deposit", "استرداد": "refund", "فلوس": "refund",
    "دفع": "payment", "بطاقة": "card", "فيزا": "visa", "رصيد": "prepaid",
    "حادث": "accident", "سرقة": "theft", "اتسرقت": "stolen", "ضاع": "lost",
    "تلف": "damage", "عطل": "fault", "صيانة": "maintenance", "فرامل": "brake",
    "كاوتش": "tyre", "إطار": "tyre", "محطة": "hub", "محطات": "hubs",
    "كهربا": "electric", "كهربائي": "electric", "مدى": "range", "بطارية": "charging",
    "عمر": "age", "سن": "age", "سنين": "age", "مرور": "traffic", "إشارة": "light",
    "ممنوع": "not allowed", "ينفع": "can", "أعمل": "do", "إيه": "what", "ازاي": "how",
    "كام": "how much", "فين": "where", "امتى": "when", "ليه": "why",
    "مسارات": "routes", "مسار": "route", "بيانات": "data", "خصوصية": "data",
    "شركة": "business", "جامعة": "universities", "إيصال": "receipt", "فواتير": "invoice",
    "إلغاء": "cancel", "ألغي": "cancel", "تجميد": "freezing", "أجمد": "freezing",
    "وقت": "time", "دقيقة": "minutes", "ساعة": "hours", "يوم": "day",
    "منطقة": "area", "خارج": "outside", "تأخير": "late", "غرامة": "fee",
    "أمشي": "ride", "أركب": "ride", "أسوق": "ride", "بتتحفظ": "kept", "تتحفظ": "kept",
    "قد": "how long", "مدة": "how long", "مخالفة": "fine", "غرامات": "fines",
    "راكب": "passenger", "سلة": "basket", "شنطة": "basket", "هاتف": "phone",
    "موبايل": "phone", "تأمين_مفقود": "lost bike fee",
}

ARABIC = re.compile(r"[\u0600-\u06ff]")


def translate(question):
    """Map an Arabic question onto English terms, leaving English questions alone."""
    if not ARABIC.search(question):
        return question
    words = WORD.findall(question) if False else re.findall(r"[\u0600-\u06ff]+", question)
    mapped = []
    for w in words:
        for candidate in (w, w[2:] if w.startswith("ال") else w):
            if candidate in GLOSS:
                mapped.append(GLOSS[candidate])
                break
    return " ".join(mapped) if mapped else question


INDEX = Index(corpus.documents())

SENTENCE = re.compile(r"(?<=[.!?])\s+")
FOLLOWUP = set("it its that this they them those these one ones there".split())


def sentences(doc):
    return [s.strip() for s in SENTENCE.split(doc["text"]) if s.strip()]


def answer(question, history=(), floor=1.6):
    """Return the answer, the passages used, and whether it refused.

    A short follow-up question borrows the words of the previous question, so
    "and the second one?" still lands on the right entry.
    """
    question = translate(question)
    q_tokens = tokens(question)
    used_followup = False
    if len(q_tokens) <= 4 and history:
        prev = tokens(history[-1])
        q_tokens = list(dict.fromkeys(q_tokens + prev))
        used_followup = True

    hits = INDEX.search(" ".join(q_tokens), limit=3)
    if not hits or hits[0]["score"] < floor:
        return {"refused": True, "answer": None, "passages": [], "followup": used_followup}

    best = hits[0]["doc"]
    q = set(q_tokens)
    ranked = sorted(sentences(best), key=lambda s: -len(q & set(tokens(s))))
    pick = [s for s in ranked[:2] if q & set(tokens(s))]
    return {
        "refused": False,
        "answer": " ".join(pick) if pick else sentences(best)[0],
        "passages": [{"id": h["doc"]["id"], "title": h["doc"]["title"],
                      "topic": h["doc"]["topic"], "score": h["score"],
                      "text": h["doc"]["text"]} for h in hits],
        "followup": used_followup,
    }
