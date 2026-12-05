"""Resolve an explicit spoken correction such as 'Monday, sorry, Tuesday'."""
import re

DAY = r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)"
CORRECTION = re.compile(
    rf"\b{DAY}\b[ \t]*,?[ \t]+sorry[ \t]*,?[ \t]+(?P<day>{DAY})\b",
    re.IGNORECASE,
)


def clean_dictation(text):
    return CORRECTION.sub(lambda match: match["day"], text)
