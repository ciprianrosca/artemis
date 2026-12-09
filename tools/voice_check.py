#!/usr/bin/env python3
"""Check free-text application answers and cover letters for common "written by AI" tells.

  python tools/voice_check.py applications/<folder>/answers.txt
  python tools/voice_check.py applications/<folder>/cover.md

Many application systems now run an AI-writing screen, and recruiters skim for the same tells.
This flags the patterns those screens and readers notice most: em/en dashes, semicolons, colon
lead-ins, bold labels and bullet lists in prose, stock phrases, and sentences that are all the same
length. It checks only the text the user pastes: in answers.txt it skips the header lines, the
"---- Question ----" lines, short answers (admin fields) and the "Notes" section.

No checker can promise a pass: AI detectors are unreliable. This removes the obvious tells; the
user reading each answer aloud and changing what doesn't sound like them does the rest.
Exit code 1 when something is flagged. Stdlib only.
"""
import re
import statistics
import sys

from common import utf8_console

utf8_console()

STOCK = [
    "in other words", "the lesson", "i'd defend", "delve", "leverage", "leveraging", "seamless",
    "robust", "moreover", "furthermore", "additionally", "testament", "crucial", "pivotal",
    "landscape", "foster", "notably", "it's worth noting", "in today's", "fast-paced",
    "passionate about", "game-changer", "game changer", "synergy", "spearhead", "spearheaded",
    "navigate the", "tapestry", "unwavering", "holistic", "at the end of the day", "not only",
    "i am excited to", "i'm excited to", "thrilled", "ever-evolving", "cutting-edge",
    "deep dive", "journey", "empower", "elevate", "harness the", "unlock",
]
MIN_PROSE_WORDS = 40  # shorter answers (dropdowns, URLs, one-liners) are not checked


def answers(text):
    """Yield (label, body) for each pasteable answer in an answers.txt / answers.md / cover file."""
    text = text.replace("\r\n", "\n")
    text = re.split(r"\n---- Notes[^\n]*----\n|\n---\n\s*\n?Notes:", text)[0]
    parts = re.split(r"\n(?:---- (.+?) ----|\*\*(.+?)\*\*)\n", "\n" + text)
    if len(parts) == 1:  # a cover letter: the whole file is the answer
        yield "text", re.sub(r"^#.*\n", "", text)
        return
    for i in range(1, len(parts), 3):
        label = parts[i] or parts[i + 1]
        yield label, parts[i + 2].strip()


def check(body):
    issues = []
    prose = re.sub(r"https?://\S+", "", body)
    for ch, name in (("—", "em dash"), ("–", "en dash"), (";", "semicolon")):
        if ch in prose:
            issues.append(f"{prose.count(ch)} {name}(s)")
    colons = re.findall(r"\b\w+:(?=\s)", prose)
    colons = [c for c in colons if not re.fullmatch(r"\d+:", c)]
    if colons:
        issues.append(f"colon lead-ins: {', '.join(colons[:4])}")
    if "**" in prose or re.search(r"^\s*[-*•] ", prose, re.M):
        issues.append("bold labels or bullet list: write paragraphs")
    low = prose.lower()
    found = [p for p in STOCK if re.search(r"\b" + re.escape(p) + r"\b", low)]
    if found:
        issues.append("stock phrases: " + ", ".join(found))
    sents = [s for s in re.split(r"(?<=[.!?])\s+", prose.strip()) if len(s.split()) > 1]
    if len(sents) >= 5:
        lens = [len(s.split()) for s in sents]
        if statistics.pstdev(lens) < 4:
            issues.append(f"sentences all about the same length ({min(lens)}-{max(lens)} words): vary them")
    return issues


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as fh:
        text = fh.read()
    flagged = 0
    for label, body in answers(text):
        if len(body.split()) < MIN_PROSE_WORDS:
            continue
        issues = check(body)
        name = label if len(label) <= 70 else label[:67] + "..."
        if issues:
            flagged += 1
            print(f"FLAG  {name}")
            for i in issues:
                print(f"      - {i}")
        else:
            print(f"ok    {name}")
    print("Voice check: " + ("clean." if not flagged else f"{flagged} answer(s) to rewrite."))
    sys.exit(1 if flagged else 0)


if __name__ == "__main__":
    main()
