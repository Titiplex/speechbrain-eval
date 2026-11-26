from collections import Counter, defaultdict
from statistics import mean


def campaign_summary(rows):
    choices = defaultdict(Counter)
    ratings = defaultdict(list)
    transcriptions = []
    for row in rows:
        kind = row.get("protocol_response")
        corpus = row.get("protocol_corpus")
        if kind == "ab":
            choices[(corpus, row["protocol_dimension"])][row["ChoiceBetween_sys1_sys2"]] += 1
        elif kind == "rating":
            system = row["protocol_target"]
            ratings[(corpus, system)].append(int(row["MOS_score_" + system]))
        elif kind == "transcription":
            transcriptions.append({
                "participant": row["user_pseudo"],
                "line": row["protocol_item"],
                "system": row["protocol_target"],
                "text": row["transcription"],
            })
    return {
        "choices": [{"corpus": corpus, "dimension": dimension, "counts": counts}
                    for (corpus, dimension), counts in choices.items()],
        "ratings": [{"corpus": corpus, "system": system, "n": len(values), "mean": mean(values)}
                    for (corpus, system), values in ratings.items()],
        "transcriptions": transcriptions,
    }
