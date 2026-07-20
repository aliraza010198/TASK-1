"""
Project 1: Rule-Based AI Chatbot - "The Logic Engine"
DecodeLabs Industrial Training Kit - Artificial Intelligence

Specification (from the Project 1 briefing deck, "The Logic Skeleton"):
    [x] INPUT LOOP    : Continuous 'while' cycle.
    [x] SANITIZATION  : Handle case & whitespace.
    [x] KNOWLEDGE BASE: Dictionary with 5+ intents.
    [x] FALLBACK      : Default response for unknowns.
    [x] EXIT STRATEGY : Clean break command.

Architecture: the IPO model.
    INPUT   -> sanitization & normalization   (get_clean_input)
    PROCESS -> intent matching via hash map   (match_intent)
    OUTPUT  -> response generation            (respond)

A note on the design, because it is the whole point of this project:
the briefing calls the long if/elif ladder an ANTI-PATTERN - it is O(n),
so every new rule slows the bot down and adds technical debt. The pivot is
to a DICTIONARY (hash map), where a lookup is O(1) no matter how many
intents exist. This file uses a dictionary knowledge base with an inverted
keyword index, so adding the 500th intent costs exactly as much lookup time
as the first.
"""

import random

BOT_NAME = "Deco"
MAX_PHRASE_WORDS = 3          # longest multi-word key in the index


# ---------------------------------------------------------------------------
# THE KNOWLEDGE BASE
#
# One dictionary. Each intent holds the patterns that trigger it and the
# responses it can reply with. Adding an intent = adding a dict entry;
# no control flow is touched.
# ---------------------------------------------------------------------------

KNOWLEDGE_BASE = {
    "greeting": {
        "priority": 2,
        "patterns": ["hello", "hi", "hey", "hii", "heya", "yo", "greetings",
                     "good morning", "good afternoon", "good evening",
                     "what's up", "whats up", "sup"],
        "responses": [
            "Hello there! I'm {bot}. How are you doing today?",
            "Hi! {bot} here, ready to chat.",
            "Hey! Nice to see you. What's on your mind?",
        ],
    },

    "exit": {
        "priority": 1,                      # highest priority - always wins
        "patterns": ["bye", "goodbye", "exit", "quit", "see you", "good night",
                     "cya", "farewell"],
        "responses": [
            "Goodbye! It was lovely talking to you.",
            "See you later! Come back any time.",
            "Bye bye! Have a great day ahead.",
        ],
        "terminates": True,                 # <-- the clean break command
    },

    "wellbeing_query": {
        "priority": 3,
        "patterns": ["how are you", "how r u", "how are u", "how do you do",
                     "how is it going", "hows it going"],
        "responses": [
            "I'm running perfectly, thank you for asking! How about you?",
            "All my rules are firing correctly - so, excellent. And you?",
        ],
    },

    "user_happy": {
        "priority": 3,
        "patterns": ["i am good", "i am great", "i am fine", "i am happy",
                     "im good", "im great", "im happy", "i'm good", "i'm happy",
                     "doing well", "feeling great"],
        "responses": [
            "That's wonderful to hear! Keep that energy going.",
            "Great! Good moods make for good conversations.",
        ],
    },

    "user_sad": {
        "priority": 3,
        "patterns": ["i am sad", "i am bad", "i am tired", "i am upset",
                     "im sad", "im tired", "i'm sad", "i'm tired",
                     "feeling low", "not good", "feeling down"],
        "responses": [
            "I'm sorry you're feeling that way. I hope your day gets better soon.",
            "That sounds tough. I'm only a rule engine, but I'm listening.",
        ],
    },

    "identity": {
        "priority": 3,
        "patterns": ["your name", "who are you", "what are you", "introduce yourself"],
        "responses": [
            "I'm {bot}, a rule-based chatbot built at DecodeLabs. "
            "No neural networks here - every answer is a lookup in my knowledge base.",
        ],
    },

    "creator": {
        "priority": 3,
        "patterns": ["who made you", "who created you", "your creator", "who built you"],
        "responses": ["I was built by an AI Engineering intern at DecodeLabs as Project 1."],
    },

    "age": {
        "priority": 3,
        "patterns": ["your age", "how old are you"],
        "responses": ["I don't age - I'm a dictionary of intents. But I was written today!"],
    },

    "thanks": {
        "priority": 3,
        "patterns": ["thank you", "thanks", "thankyou", "thx", "appreciate it"],
        "responses": ["You're most welcome!", "Any time - that's what I'm here for."],
    },

    "apology": {
        "priority": 3,
        "patterns": ["sorry", "my bad", "apologies"],
        "responses": ["No worries at all. Rules don't hold grudges."],
    },

    "time": {
        "priority": 3,
        "patterns": ["time", "what time"],
        "responses": ["__DYNAMIC_TIME__"],
    },

    "date": {
        "priority": 3,
        "patterns": ["date", "what day", "today"],
        "responses": ["__DYNAMIC_DATE__"],
    },

    "joke": {
        "priority": 3,
        "patterns": ["joke", "make me laugh", "funny", "something funny"],
        "responses": [
            "Why did the programmer quit his job? He didn't get arrays.",
            "I told my computer I needed a break, and it said 'No problem, I'll go to sleep.'",
            "Why do Java developers wear glasses? Because they can't C#.",
        ],
    },

    "help": {
        "priority": 3,
        "patterns": ["help", "what can you do", "commands", "options"],
        "responses": ["__DYNAMIC_HELP__"],
    },

    "weather": {
        "priority": 3,
        "patterns": ["weather", "temperature", "raining", "is it hot"],
        "responses": ["I can't check the weather - I have no internet access. Try looking outside!"],
    },

    "about_ai": {
        "priority": 3,
        "patterns": ["ai", "artificial intelligence", "machine learning", "deep learning"],
        "responses": [
            "AI is about making machines behave intelligently. I'm the deterministic kind - "
            "a white box. Every output of mine is fully traceable back to a rule.",
        ],
    },

    "about_python": {
        "priority": 3,
        "patterns": ["python", "programming", "code", "coding"],
        "responses": ["Python is my native language. My whole brain is one dictionary in a .py file."],
    },
}

# The default served whenever a lookup misses. Shaped like a real intent so it
# can be handed straight to KNOWLEDGE_BASE.get() as the fallback argument.
FALLBACK_INTENT = {
    "priority": 99,
    "patterns": [],
    "responses": [
        "Hmm, that intent isn't in my knowledge base yet. Can you rephrase it?",
        "I'm a rule engine - if it's not in my dictionary, I can't fake it. Try 'help'!",
        "No matching intent found. Type 'help' to see what I understand.",
    ],
}


# ---------------------------------------------------------------------------
# THE INVERTED INDEX  (the "pivot to hash maps" from the briefing)
#
# Built once at startup: every pattern becomes a key pointing at its intent.
# Matching is then a dictionary lookup instead of a scan through every rule.
# ---------------------------------------------------------------------------

def build_index(knowledge_base):
    index = {}
    for intent_name, intent in knowledge_base.items():
        for pattern in intent["patterns"]:
            index[pattern] = intent_name
    return index


INTENT_INDEX = build_index(KNOWLEDGE_BASE)


# ---------------------------------------------------------------------------
# INPUT: sanitization & normalization
# ---------------------------------------------------------------------------

def sanitize(raw_input):
    """
    'HELLO!!  ' and 'hello' must reach the same intent.
    Lowercase, strip whitespace, and drop punctuation.
    """
    text = raw_input.lower().strip()
    return "".join(ch for ch in text if ch.isalnum() or ch.isspace() or ch == "'").strip()


# ---------------------------------------------------------------------------
# PROCESS: intent matching
# ---------------------------------------------------------------------------

def match_intent(clean_text):
    """
    Slide every window of 1..MAX_PHRASE_WORDS words against the index.

    Cost depends on the length of the user's sentence, NOT on how many intents
    exist - that is the whole benefit of the hash map over the if-elif ladder.
    Longer phrases are tried first so "how are you" beats the bare "you", and
    ties are broken by the intent's priority so "bye" always terminates.
    """
    words = clean_text.split()
    if not words:
        return None

    hits = []
    for size in range(min(MAX_PHRASE_WORDS, len(words)), 0, -1):
        for start in range(len(words) - size + 1):
            phrase = " ".join(words[start:start + size])
            intent_name = INTENT_INDEX.get(phrase)          # <-- O(1) lookup
            if intent_name:
                priority = KNOWLEDGE_BASE[intent_name]["priority"]
                # Prefer high priority, then longer phrase matches
                hits.append((priority, -size, intent_name))

    if not hits:
        return None

    hits.sort()
    return hits[0][2]


# ---------------------------------------------------------------------------
# OUTPUT: response generation
# ---------------------------------------------------------------------------

def build_help_text():
    lines = ["Here is what I currently understand:"]
    for name, intent in KNOWLEDGE_BASE.items():
        sample = ", ".join(intent["patterns"][:3])
        lines.append(f"  - {name:<16} e.g. {sample}")
    lines.append(f"\n({len(KNOWLEDGE_BASE)} intents loaded from the knowledge base.)")
    return "\n".join(lines)


def render(response):
    """Expand the dynamic placeholders that can't be stored as static text."""
    from datetime import datetime

    if response == "__DYNAMIC_TIME__":
        return f"The current time is {datetime.now().strftime('%I:%M %p')}."
    if response == "__DYNAMIC_DATE__":
        return f"Today's date is {datetime.now().strftime('%d %B %Y')}."
    if response == "__DYNAMIC_HELP__":
        return build_help_text()
    return response.format(bot=BOT_NAME)


def respond(clean_text):
    """
    Return (reply, keep_running).

    keep_running is False only when the matched intent is flagged as
    terminating - the clean break command from the specification.
    """
    if not clean_text:
        return "You didn't type anything. I'm listening whenever you're ready.", True

    intent_name = match_intent(clean_text)

    # The .get() method - the professional approach from the briefing.
    # Lookup and fallback resolve in a SINGLE atomic operation, instead of
    # a lookup followed by a separate `if result is None` branch.
    intent = KNOWLEDGE_BASE.get(intent_name, FALLBACK_INTENT)

    reply = render(random.choice(intent["responses"]))
    keep_running = not intent.get("terminates", False)   # <-- EXIT STRATEGY

    return reply, keep_running


# ---------------------------------------------------------------------------
# THE HEARTBEAT: the continuous loop
# ---------------------------------------------------------------------------

def main():
    print("=" * 62)
    print(f"   {BOT_NAME} - The Logic Engine  |  DecodeLabs Project 1")
    print("=" * 62)
    print(f"Knowledge base loaded: {len(KNOWLEDGE_BASE)} intents, "
          f"{len(INTENT_INDEX)} indexed patterns.")
    print(f"{BOT_NAME}: Hi! I'm {BOT_NAME}. Type 'help' to see what I know, or 'bye' to leave.")
    print("-" * 62)

    while True:                                    # <-- INPUT LOOP
        try:
            raw = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print()
            print(f"{BOT_NAME}: Session ended. Goodbye!")
            break

        clean_text = sanitize(raw)                 # <-- SANITIZATION
        reply, keep_running = respond(clean_text)  # <-- PROCESS + OUTPUT
        print(f"{BOT_NAME}: {reply}")

        if not keep_running:                       # <-- CLEAN BREAK
            break

    print("-" * 62)
    print("Chat session closed.")


if __name__ == "__main__":
    main()
