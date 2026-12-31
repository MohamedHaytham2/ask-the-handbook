# Ask the Handbook

A chat that answers only from a fixed handbook of fifty-nine entries, and says it does not know when nothing in the handbook matches.

Every answer carries the entries it used, with the retrieval score, so you can check the source instead of trusting the sentence.

## How to run

```
python3 app.py
```

Open http://127.0.0.1:8099. Python 3.8 or newer, standard library only. `python3 bench.py` regenerates `results.json`. `python3 -m unittest` runs the tests.

## How it answers

1. **Score.** BM25 over the fifty-nine entries, with a light suffix stemmer, stop words removed, and the entry title weighted double so a specific entry beats a general one. Nothing is downloaded and there is no model.
2. **Refuse.** If the best score is under a floor, the chat refuses instead of answering with the nearest thing.
3. **Pick sentences.** From the best entry, the one or two sentences that share the most words with the question become the answer.
4. **Follow-ups.** A question of four tokens or fewer borrows the words of the previous question, so "and how much is it?" still lands on the right entry.
5. **Arabic.** The handbook is written in English. An Arabic question is mapped onto English terms through a glossary of about a hundred words before scoring, so it reaches the same entries. The interface itself is fully translated and flips right to left.

## Measured

Twenty-four questions written separately from the handbook, plus six off-topic questions and four follow-ups, from `results.json`:

| what | value |
| --- | --- |
| right entry first | 16 / 24 (67%) |
| right entry in the top three | 20 / 24 (83%) |
| off-topic questions refused | 6 / 6 |
| follow-ups that stayed on topic | 4 / 4 |
| mean time to answer | 0.062 ms |
| p95 | 0.073 ms |

Every miss is listed in `results.json`. The pattern in them is worth saying plainly: the misses are questions phrased in words the handbook does not use. "What if I never bring the bike back" reaches Parking instead of Lost bike fee, and "how do I report a broken brake" reaches Reporting a broken dock, because both share most of their words with the wrong entry.

Arabic questions were spot-checked separately: "how much is the monthly pass" and "what if the dock is full" reach the right entry, while "can I ride on the pavement" lands on Ride length and "how long are routes kept" lands on Receipts. The glossary is a word map, not a translation, and that is the honest limit of it.

## Limitations

- The handbook is small and written by hand for this project, so the scores are only meaningful inside it.
- Retrieval is lexical. A question using a word the handbook never uses will miss, and there is no embedding to fall back on.
- The answer is sentences lifted from the entry, not generated text, so it can read as clipped.
- The Arabic glossary covers common question words and nouns. A longer or more idiomatic Arabic question will often fall through to the English words it happens to contain.
- No conversation memory beyond the previous question, no re-ranking, no spelling correction.
- The sources panel shows the passages for the last answer only.

## In plain language

If someone asks what this is: it is a chat that can only answer from one small rulebook. You ask a question, it finds the closest entries by counting shared words, answers with the sentence that matches, and shows you exactly which entries it read. If nothing is close, it says it does not know rather than making something up. It gets the right entry first about two times out of three, which is the number worth knowing before trusting it.

## Files

- `corpus.py` the fifty-nine handbook entries
- `retrieve.py` BM25, the refusal floor, sentence picking, follow-ups, the Arabic glossary
- `questions.py` the twenty-four written questions, six off-topic questions and four follow-ups
- `bench.py` the measurement, writes `results.json`
- `app.py` the standard-library server
- `static/` the page: thread, citation chips, scored sources panel, starter questions
- `test_retrieve.py` unit tests
