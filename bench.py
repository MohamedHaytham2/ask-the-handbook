"""Measure the chat's retrieval: does the right entry come back, and does it stay quiet."""

import json
import time

import questions
import retrieve


def run():
    top1 = top3 = 0
    misses = []
    times = []
    for q, expected in questions.QUESTIONS:
        t0 = time.perf_counter()
        res = retrieve.answer(q)
        times.append((time.perf_counter() - t0) * 1000.0)
        titles = [p["title"] for p in res["passages"]]
        if titles and titles[0] == expected:
            top1 += 1
        elif titles and expected in titles[:3]:
            top3 += 1
        if expected not in titles:
            misses.append({"question": q, "expected": expected, "got": titles[:1]})
        elif titles[0] != expected:
            misses.append({"question": q, "expected": expected, "got": titles[:1], "note": "right entry, not first"})

    refused_ok = 0
    refused_wrong = []
    for q in questions.OFF_TOPIC:
        res = retrieve.answer(q)
        if res["refused"]:
            refused_ok += 1
        else:
            refused_wrong.append({"question": q, "answered_with": res["passages"][0]["title"]})

    follow_ok = 0
    follow_total = 0
    followups = [
        ("what are the bike types", "how much extra is it", "Bike types"),
        ("how do I report an accident", "who do I tell first", "Accidents"),
        ("what is the student rate", "how do I prove it", "Student rate"),
        ("what happens if the dock is full", "how far is the next one", "Full dock"),
    ]
    for first, second, expected in followups:
        follow_total += 1
        res = retrieve.answer(second, history=[first])
        if res["passages"] and res["passages"][0]["title"] == expected:
            follow_ok += 1

    times.sort()
    n = len(questions.QUESTIONS)
    results = {
        "questions": n,
        "top1": top1,
        "top1_rate": round(top1 / n, 4),
        "in_top3": top1 + top3,
        "in_top3_rate": round((top1 + top3) / n, 4),
        "off_topic_questions": len(questions.OFF_TOPIC),
        "correctly_refused": refused_ok,
        "mean_ms": round(sum(times) / len(times), 3),
        "p95_ms": round(times[int(len(times) * 0.95) - 1], 3),
        "followups_correct": follow_ok,
        "followups": follow_total,
        "misses": misses,
        "wrongly_answered": refused_wrong,
    }
    with open("results.json", "w") as fh:
        json.dump(results, fh, indent=2)
    print(json.dumps({k: v for k, v in results.items() if k not in ("misses", "wrongly_answered")}, indent=2))
    print("misses:", json.dumps(misses, indent=1))
    print("wrongly answered:", json.dumps(refused_wrong, indent=1))


if __name__ == "__main__":
    run()
