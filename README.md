# Task 1 — Rule-Based AI Chatbot 🤖

**DecodeLabs Industrial Training Kit | Artificial Intelligence — Project 1: The Logic Engine**

## Goal
Create a simple rule-based chatbot that responds to predefined user inputs.

## Specification checklist

The briefing deck's "Logic Skeleton" slide lists five required elements:

| Spec item | Status | Where |
|---|---|---|
| **INPUT LOOP** — continuous `while` cycle | ✅ | `main()` |
| **SANITIZATION** — handle case & whitespace | ✅ | `sanitize()` |
| **KNOWLEDGE BASE** — dictionary with 5+ intents | ✅ | `KNOWLEDGE_BASE` — **17 intents** |
| **FALLBACK** — default response for unknowns | ✅ | `FALLBACK_INTENT` via `.get()` |
| **EXIT STRATEGY** — clean break command | ✅ | `terminates` flag on the `exit` intent |

## Run it

```bash
python3 chatbot.py
```

Standard library only — no installation needed.

## Architecture: the IPO model

```
INPUT   →  sanitization & normalization   (sanitize)
PROCESS →  intent matching via hash map   (match_intent)
OUTPUT  →  response generation            (respond)
```

## The key design decision: dictionary, not if-elif

The deck is explicit that a long `if/elif` ladder is an **anti-pattern**:

> Performance: Linear Complexity O(n). Maintenance: High Technical Debt. Status: UNSTABLE.

So the knowledge base is a **dictionary**, and an inverted index (`INTENT_INDEX`)
maps every pattern → its intent at startup. Matching is then a hash lookup:

```python
intent_name = INTENT_INDEX.get(phrase)     # O(1), not O(n)
```

The cost of matching scales with the length of the user's *sentence*, not with
the number of intents. Adding the 500th intent costs the same lookup time as
the first. Adding an intent is a dict entry — no control flow is touched.

`match_intent()` slides 1–3 word windows over the input so multi-word phrases
like `"how are you"` are matched before single words, and an intent `priority`
breaks ties so `"bye"` always terminates cleanly.

### The `.get()` method — the professional approach

The deck singles out `.get()` as the idiom to use, because it resolves lookup
**and** fallback in one atomic operation:

```python
intent = KNOWLEDGE_BASE.get(intent_name, FALLBACK_INTENT)
```

That replaces a lookup followed by a separate `if result is None:` branch.
`FALLBACK_INTENT` is deliberately shaped like a real intent (same keys), so it
drops straight into the same code path with no special-casing downstream.

## Bug found during testing

The first version matched keywords with a plain `word in text` substring check.
`"yo"` is a greeting keyword, and it matches *inside* `"your name"` — so
`"what is your name"` was answered with a greeting instead of the bot's
identity, and `"how are you"` broke the same way.

The dictionary rewrite fixes this structurally: matching now happens on whole
word tokens, so `"your name"` tokenises to `["your", "name"]` and `"yo"` can
never match a fragment of another word.

## Sample run

```
Knowledge base loaded: 17 intents, 92 indexed patterns.
You: HELLO!!
Deco: Hey! Nice to see you. What's on your mind?
You: what is your name
Deco: I'm Deco, a rule-based chatbot built at DecodeLabs...
You: i am sad
Deco: I'm sorry you're feeling that way. I hope your day gets better soon.
You: random gibberish xyz
Deco: Hmm, that intent isn't in my knowledge base yet. Can you rephrase it?
You: bye
Deco: See you later! Come back any time.
```

Note `HELLO!!` → matched after sanitization strips case and punctuation.

## Why this matters (the "white box" argument)

The deck frames rule-based systems as the deterministic counterpart to an LLM:
traceable (input → logic → output, no mystery), safe (zero hallucination risk),
and compliance-friendly. In production these become **AI guardrails** — the
deterministic filter wrapped around a probabilistic model.

## Key Skills demonstrated
Control flow, decision-making logic, hash-map design, basic AI concepts.
