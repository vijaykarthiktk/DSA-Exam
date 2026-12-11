# Case Study 27 — Presentation Outline & Demo Script

A 6-slide / ~2-minute presentation for the "short demonstration" deliverable.
Run `python3 autocomplete_trie.py --demo` live during Slide 5.

---

## Slide 1 — Title
**Case Study No. 27: Search Autocomplete Index**
Data Structures and Algorithms – III · Semester V
*Name / Reg. No: ______ (fill in before presenting)*

## Slide 2 — The Real-World Problem
- A search box must suggest words **while the user is still typing** ("app…" → *apple, application, apply*).
- It must also accept **new words** being added all day.
- Requirement: answer must be fast **even when the dictionary has lakhs of words** — scanning every word per keystroke is too slow.

## Slide 3 — The Model: a Trie (Prefix Tree)
- One node per character; the path from the root spells the word/prefix.
- Words with a common prefix **share nodes**: `car`, `card`, `care`, `cat` share `c → a`.
- A node with `frequency` remembers how often its word was searched → used for ranking.
- (Show the trie diagram from the report.)

## Slide 4 — Why a Trie? (Algorithm-Selection Justification)
| Approach | Prefix lookup | Insert | Verdict |
|---|---|---|---|
| Scan every word | O(N·m) per keystroke | O(1) | Too slow as N grows |
| Sorted array + binary search | O(m·log N + k) | O(N) shifting | Lookup fine, insert costly |
| Hash map per prefix | O(m) | O(m) | Duplicates every suffix under every prefix — memory blows up |
| **Trie (chosen)** | **O(m + k log k)** | **O(m)** | Predictable, length-only predictable |

Key line: *"In a trie, lookup time depends on the prefix you typed — not on the dictionary size."*

## Slide 5 — Live Demo
Run: `python3 autocomplete_trie.py --demo`
Walk through: loaded dictionary → `search` (exact vs prefix) → `starts_with` →
suggestions ranked by frequency → ranking changes after extra inserts →
delete + node pruning → invalid input rejected → memory saving from shared prefixes.
Then optionally open the interactive menu and type a prefix live.

## Slide 6 — Complexity, Memory Trade-off & Limitations
- Insert / Search / StartsWith: **O(m)**, m = word length. Suggestions: **O(m + k log k)**.
- Memory: shared prefixes stored once (measured: 23,261 nodes vs 97,800 characters for 17,160 words, −76%), but each Python node object costs ~185 bytes — in C++ with compact nodes this overhead largely disappears.
- Limitations: alphabet must be fixed in advance; suggestions collect the whole matching subtree before ranking; spelling mistakes ("aple") find nothing — a real engine adds edit-distance/fuzzy matching.
- Future work: radix (compressed) trie, top-k heap instead of full sort, persistence/ranking from real query logs.

---

## 2-Minute Spoken Script

1. "A search service must suggest completions after every keystroke and accept new terms continuously. Scanning the whole dictionary on every keystroke is O(N) and cannot keep up."
2. "We model the dictionary as a trie: each node is one character, and words sharing a prefix share nodes. Typing 'app' simply walks three edges — elapsed time depends on the three letters typed, not on dictionary size."
3. "Each word-end node stores a frequency, so when we collect all words under the prefix we can rank the most-searched ones first — that is what makes the suggestions feel smart."
4. "Insertion creates only the missing suffix nodes, search checks the end-of-word flag so a mere prefix like 'appl' is not confused with a word, and delete prunes nodes that are no longer needed."
5. "Measured on 17,160 generated words, 200 prefix queries took about 5 ms with the trie versus about 54 ms scanning the list — roughly eleven times faster on this machine, and the gap grows with dictionary size. The trie stored 76% fewer units than storing every word separately. The honest trade-off is memory: per-node overhead in Python is high, which is why production systems use compressed tries in compiled languages."

## Likely Viva Questions (with one-line answers)

- **Why not a binary search tree / hash set?** A hash set answers exact search in O(m) but cannot find *all words with a prefix* without scanning everything; a BST of words needs O(k log N)-style range extraction and O(N) inserts in an array. The trie gives prefix enumeration directly.
- **Time complexity of insert?** O(m), m = word length — one edge per character, each step a dict lookup.
- **`search("appl")` when "apple" is stored?** False — the node exists but its end-of-word flag is false. That flag is precisely what separates a prefix from a word.
- **How is frequency stored and used?** `frequency` counter on the word-end node, incremented per insert; suggestions sort by `(-frequency, word)`.
- **Memory trade-off?** Shared prefixes saved, but one object+dict per node costs more bytes than the characters saved in Python; mitigations used here: `__slots__`, dict-of-present-edges instead of 26-slot arrays; production: radix/double-array tries.
- **What if a prefix matches 1 lakh words?** `get_suggestions` currently collects the whole subtree (output-sensitive) then sorts; a top-k heap bounds kept results to the limit, and production systems cap subtree exploration.
- **Empty prefix?** Treated as invalid: `starts_with("") → False`, suggestions `[]` — a UI would not query before the first character.
