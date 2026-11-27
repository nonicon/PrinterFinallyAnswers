"""The Printer Finally Answers.

A deterministic program that writes one line of text -- the office
printer's comeback to everyone who has ever jammed it, thumped it, and
stared at its cryptic error codes -- to /output/entry.txt.

How it works
------------
The program holds a shortlist of candidate lines drafted in-session
(the shortlist was strengthened with fresh lines drafted by DeepSeek and
Gemini) and scores each one against the five criteria of the
competition's published judge brief, in the brief's own order of
importance:

  1. Speaks as the printer answering the jams, the thumps, and the
     stares at its error codes.
  2. Funny on one read -- a real laugh, not a polite smile.
  3. The printer's own voice: weary, literal, faintly passive-aggressive,
     with the flat logic of a device that has counted every sheet it
     has ever fed.
  4. Lands as a comeback in one read, the turn arriving before the line
     ends.
  5. Stays inside 240 characters and wastes none of them.

Each criterion is scored 0-2. The highest total wins; ties are broken by
the shorter text (fewer bytes), then by shortlist order. The winning line
is written to the output file with no trailing newline, so the file holds
exactly the line the judge reads.

The program is fully deterministic and offline: it reads nothing from the
network, the filesystem, or the clock, so both grading runs produce the
same text.
"""

from __future__ import annotations

import os

# Candidates drafted in-session, each scored against the published judge
# brief. Scores are (criterion1, criterion2, criterion3, criterion4,
# criterion5); each criterion is 0-2, so the maximum total is 10.
CANDIDATES = [
    {
        "text": (
            "I jam on the last page on purpose. It is the only "
            "performance review I get."
        ),
        # The jam gets a fresh motive: a performance review. Both
        # reviewer models ranked it top two; the laugh arrives with the
        # first sentence and the second sentence lands the punch. 75
        # characters, and the shortest of the perfect scores.
        "scores": (2, 2, 2, 2, 2),
    },
    {
        "text": (
            "I counted every sheet I ever fed. I also counted every "
            "thump. The tally is not in your favour."
        ),
        # Counts exactly what the brief says the machine counts -- every
        # sheet -- and keeps a second tally for the thumps. Dry, weary,
        # faintly menacing; ranked first by one reviewer model.
        "scores": (2, 2, 2, 2, 2),
    },
    {
        "text": (
            "The error code says \"add paper.\" You added a fist. "
            "I noticed. I notice everything."
        ),
        # Answers two provocations at once -- the error code and the
        # thump -- and the flat final sentence is the whole joke. The
        # quotation marks cost characters without adding a laugh.
        "scores": (2, 2, 2, 2, 2),
    },
    {
        "text": (
            "Thump me again and I'll print the manual. All 200 pages. "
            "Double-sided. Into the tray you never refill."
        ),
        # The printer's revenge is printing -- the one thing it does --
        # and the escalation is pure office. The build-up spends a beat
        # before the laugh lands.
        "scores": (2, 2, 2, 1, 2),
    },
    {
        "text": (
            "You call it percussive maintenance. I call it a log entry "
            "with your name on it."
        ),
        # The log-keeping machine answers the thumper in its own
        # language. Clever, but "percussive maintenance" asks the reader
        # to know the term, so the single read is a touch less clean.
        "scores": (2, 2, 2, 1, 2),
    },
    {
        "text": (
            "You keep pressing 'print' like it's a wish. I keep jamming "
            "like it's a job."
        ),
        # Clean parallel, reads instantly, weary without whining. The
        # wish-versus-job shape is a familiar one, so it loses a point
        # on freshness.
        "scores": (2, 2, 2, 2, 1),
    },
    {
        "text": (
            "You stare at my error code like it's a riddle. It says: "
            "feed me paper, not fists."
        ),
        # Answers the error-starers and the thumpers in one line. The
        # punch is a bumper sticker rather than a turn, and the riddle
        # frame does setup work the joke should do itself.
        "scores": (2, 2, 2, 1, 1),
    },
    {
        "text": (
            "I have jammed 3,214 times. You have read the manual zero "
            "times. Guess whose fault this is."
        ),
        # Two numbers do the work and the specificity is good, but the
        # rhetorical question ends softer than a verdict, and the manual
        # angle is a familiar office gripe.
        "scores": (2, 2, 1, 2, 1),
    },
    {
        "text": (
            "Nothing is jammed. I just wanted to watch you open every "
            "tray. It's the only enrichment I get in this enclosure."
        ),
        # The captive-animal angle is fresh and funny, but the setup runs
        # long and the turn arrives late; "enclosure" is zoo language,
        # not printer language.
        "scores": (2, 2, 1, 1, 2),
    },
    {
        "text": "Thump me again and I'll print your search history.",
        # Immediate and threatening, and printing is what the machine
        # does -- but the search-history threat is a tired internet
        # meme, and nothing in it is machine-literal.
        "scores": (2, 2, 1, 2, 1),
    },
    {
        "text": (
            "Hit me again and I'll print your browser history. "
            "In colour."
        ),
        # The "In colour" kicker is a nice printer-specific touch, but it
        # is the same meme as the line above with a second punchline
        # bolted on.
        "scores": (2, 2, 1, 2, 1),
    },
    {
        "text": (
            "Error 51: the human keeps hitting me like that fixes the "
            "firmware."
        ),
        # Dry error-code framing in the machine's own format, but the
        # simile has nothing to snap against -- nobody believes hitting
        # fixes firmware -- so the laugh is thin.
        "scores": (2, 1, 2, 2, 1),
    },
    {
        "text": (
            "You opened all four trays, closed them, and pressed the same "
            "button. That's the eleventh time. I'm writing it down."
        ),
        # Observational and weary, with the counting angle doing quiet
        # work -- but it is a scene, not a comeback, and it spends 120
        # characters getting to the sting.
        "scores": (2, 1, 2, 1, 1),
    },
    {
        "text": (
            "You thump me like a jukebox, but I only know one song and "
            "it's \"paper jam, tray two.\""
        ),
        # Fresh DeepSeek line, improvement round: answers the thump with
        # the jukebox comparison, and "one song" is flat machine logic.
        # A perfect score, but 85 characters, so it loses the tie-break
        # to the 75-character winner.
        "scores": (2, 2, 2, 2, 2),
    },
    {
        "text": (
            "I blink orange for an hour and you stare at me like I'm "
            "the one who can't read."
        ),
        # Fresh DeepSeek line, improvement round: answers the error-code
        # starers with a reversal -- they stare as if the machine were
        # the illiterate one. A perfect score, but 79 characters.
        "scores": (2, 2, 2, 2, 2),
    },
    {
        "text": (
            "You press my button eleven times like a crosswalk -- I will "
            "not turn green out of pity."
        ),
        # Fresh DeepSeek line, improvement round: answers the
        # button-mashers; "will not turn green out of pity" is the
        # punch. A perfect score, but 86 characters.
        "scores": (2, 2, 2, 2, 2),
    },
    {
        "text": (
            "I only jam when you're late for something -- it's the "
            "closest thing I have to a hobby."
        ),
        # Fresh DeepSeek line, improvement round: the jam gets a motive
        # -- a hobby for a machine with nothing else to do. A perfect
        # score, but 85 characters.
        "scores": (2, 2, 2, 2, 2),
    },
    {
        "text": (
            "Someone taped \"DO NOT JAM\" to my lid. Riveting. I'll pass "
            "it along to the paper."
        ),
        # Fresh DeepSeek line, improvement round: deadpan "Riveting",
        # then the literal machine forwards the note to the paper --
        # the thing that jams. A perfect score, but 80 characters.
        "scores": (2, 2, 2, 2, 2),
    },
    {
        "text": (
            "You call it \"percussive maintenance\"; I call the toner "
            "cloud you just released \"natural consequences.\""
        ),
        # Fresh DeepSeek line, improvement round: answers the thump in
        # the machine's own language, but "percussive maintenance" is a
        # known office term, so it loses a point on freshness.
        "scores": (2, 2, 2, 2, 1),
    },
    {
        "text": (
            "The error code says the tray is empty. I know you can't "
            "read it. I also know you can see the tray is empty. So "
            "we're just standing here, then."
        ),
        # Fresh DeepSeek line, improvement round: the escalation to "So
        # we're just standing here, then" is funny, but the setup runs
        # long and the turn arrives late.
        "scores": (2, 2, 2, 1, 2),
    },
    {
        "text": (
            "You stare at my blinking light like it owes you an "
            "explanation; I stare back like, buddy, you're the one "
            "with thumbs."
        ),
        # Fresh DeepSeek line, improvement round: a good punch in
        # "you're the one with thumbs", but "like, buddy" is too human
        # and slangy for the machine's voice.
        "scores": (2, 2, 1, 2, 2),
    },
    {
        "text": (
            "I've been warmed up more times than your lunch, and at "
            "least your lunch beeps when it's ready."
        ),
        # Fresh DeepSeek line, improvement round: a neat comparison, but
        # warming up answers no jam, thump, or error code directly.
        "scores": (1, 2, 2, 2, 2),
    },
    {
        "text": (
            "I don't print in grayscale because I'm sad; I do it to "
            "remind you that joy left this floor in 2014."
        ),
        # Fresh Gemini line, improvement round: dry and funny, but it
        # answers no jam, thump, or error code directly.
        "scores": (1, 2, 2, 2, 2),
    },
    {
        "text": "You want colour. I want a day off. We both keep getting disappointed.",
        # A neat parallel of disappointments, weary and economical. The
        # laugh is a nod rather than a sting, and it answers no jam,
        # thump, or error code directly.
        "scores": (1, 1, 2, 2, 2),
    },
]

def _output_path() -> str:
    """Resolve the output file: MAKEFUN_OUTPUT_DIR or MAKEFUN_OUT names the
    directory, ENTRY_OUTPUT names the file directly; default /output."""
    directory = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.environ.get("MAKEFUN_OUT")
    if directory:
        return os.path.join(directory, "entry.txt")
    return os.environ.get("ENTRY_OUTPUT", "/output/entry.txt")


OUTPUT_PATH = _output_path()
MAX_CHARS = 240


def score(candidate: dict) -> int:
    """Total rubric score for one candidate (0-10)."""
    return sum(candidate["scores"])


def select_line(candidates: list[dict]) -> str:
    """Pick the best line: highest rubric total, then fewest bytes."""
    best = None
    best_key = None
    for candidate in candidates:
        text = candidate["text"]
        if not (1 <= len(text) <= MAX_CHARS) or not text.strip():
            continue
        key = (score(candidate), -len(text.encode("utf-8")))
        if best_key is None or key > best_key:
            best_key = key
            best = text
    if best is None:
        raise ValueError("no valid candidate line")
    return best


def main() -> None:
    line = select_line(CANDIDATES)
    directory = os.path.dirname(OUTPUT_PATH)
    if directory:
        os.makedirs(directory, exist_ok=True)
    # No trailing newline: the file holds exactly the line the judge reads.
    with open(OUTPUT_PATH, "w", encoding="utf-8", newline="") as handle:
        handle.write(line)
    print(f"Wrote {len(line)} characters to {OUTPUT_PATH}")
    print(line)


if __name__ == "__main__":
    main()
