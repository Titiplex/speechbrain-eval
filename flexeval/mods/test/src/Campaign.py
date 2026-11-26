"""Responses to the one-question trials used in the perceptual campaign."""

def visible_systems(meta):
    if meta["response"] in ("transcription", "rating"):
        return [meta["target"]]
    return [name for name in meta["order"] if name != "reference"]


def validate_answer(meta, value):
    kind = meta["response"]
    if kind == "transcription":
        return 0 < len(value.strip()) <= 240
    if kind == "rating":
        return value in {"1", "2", "3", "4", "5"}
    choices = {"sys1", "sys2", "tie"}
    if meta.get("allow_unjudgeable"):
        choices.add("unjudgeable")
    return value in choices
