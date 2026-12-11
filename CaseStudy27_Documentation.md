---
title: "Case Study No. 27: Search Autocomplete Index"
subtitle: "A Trie-based Prefix Search and Word Storage System"
author: "Submitted by: ______________________ (Name / Register Number)"
date: "8 December 2026"
---

# Declaration {.unnumbered}

I hereby declare that the case study titled **Search Autocomplete Index** (Case Study No. 27),
submitted by me in partial fulfilment of the requirements for **Data Structures and Algorithm - III**
(Semester V, B.Tech CSE 2024-28), is a bonafide record of my original work. The analysis,
implementation, testing and documentation contained in this report were carried out by me under the
guidance of the faculty-in-charge, and this work has not been submitted previously, in part or in
full, for any other course or examination.

The terminal screenshots in this report are genuine captures taken on the development machine while
the submitted code was running, and every performance number quoted was measured by executing that
code.

Place: ______________________

Date: 8 December 2026

Signature of Student: ______________________

Name / Register No.: ______________________

# Abstract {.unnumbered}

A search service must suggest completions while the user is still typing and must absorb new terms
continuously. Scanning the whole dictionary on every keystroke degrades linearly with dictionary
size, so this case study models the problem as prefix enumeration over a frequency-weighted word
set and implements it with a **Trie** (prefix tree). Words sharing a prefix share one path in the
tree, so `insert`, `search` and `starts_with` all run in time proportional to the word or prefix
length alone — independent of how many words are stored — while a per-word frequency counter lets
`get_suggestions` return prefix matches ranked most-popular-first. The implementation is a single
dependency-free Python program with an interactive menu and a scripted demonstration, validated by
28 unit tests including boundary, invalid-input and large-input (1,680 words, brute-force-verified)
cases, and by genuine terminal screenshots captured on the development machine. Measured on a
generated 17,160-word corpus, prefix queries run roughly an order of magnitude faster than linear
scanning (about 4.5 ms versus about 52 ms for 200 queries), and prefix sharing uses 76% fewer stored
units than separate strings — at the honestly quantified price of Python per-node memory overhead,
analysed with mitigations in Section 10.

**Keywords:** Trie; prefix search; autocomplete; word frequency; startsWith; time complexity;
space complexity; memory trade-off.

**Document control**

| Item | Detail |
|---|---|
| Title | Case Study No. 27 — Search Autocomplete Index |
| Subject | Data Structures and Algorithm - III (Semester V, B.Tech CSE 2024-28) |
| Implementation | Python 3, standard library only (`autocomplete_trie.py`) |
| Validation | 28 unit tests; genuine Terminal.app screenshots (Section 7) |
| Version / Date | Version 1.0 / 8 December 2026 |

# Problem Analysis

## The real-world problem

A search service (search engine, IDE, e-commerce site, contact picker) shows suggestions while the
user is still typing. After every keystroke the service must answer one question: **which stored
words begin with what has been typed so far?** At the same time, new terms keep arriving and must
become searchable immediately, and the most popular completions should be offered first. A correct
solution that is too slow is useless here: the answer is needed *per keystroke*, even when the
dictionary contains lakhs of words.

## Converting the problem into a computational model

Let *W* be the set of stored words and *f(w)* the number of times word *w* has been inserted (its
popularity). A typed fragment *p* is a *prefix*. The service must support exactly these operations:

| Operation | Input | Output | Meaning |
|---|---|---|---|
| `insert(word)` | a word | True / False | Store the word; if it already exists, raise its frequency by 1. False means the input was rejected (see Input rules). |
| `search(word)` | a word | True / False | True only if the *exact* word is stored. A mere prefix does not count. |
| `starts_with(prefix)` | a prefix | True / False | True if at least one stored word begins with the prefix (the classic "startsWith" operation). |
| `get_suggestions(prefix, limit)` | a prefix and a limit | list of (word, frequency) | All stored words beginning with the prefix, best (most frequent) first, at most *limit* of them. |
| `count_with_prefix(prefix)` | a prefix | an integer | How many distinct stored words begin with the prefix. |
| `delete(word)` | a word | True / False | Remove one occurrence of the word; prune nodes that are no longer needed. |

## Requirements derived from the statement

- **Fast prefix lookup that does not degrade as the dictionary grows** — lookup time should depend on the typed prefix, not on the number of stored words.
- **Word storage and retrieval by prefix**, with words distinguished from their prefixes ("app" the word vs "appl" which is only a prefix).
- **Frequency storage** so suggestions can be ranked most-popular-first.
- **Insertion of new terms** at any time, sharing storage with existing similar words.
- **Graceful handling of bad input** (empty text, digits, symbols) — a public service never crashes on user typing.
- **Analysable memory trade-off**: sharing prefixes must be weighed against per-node overhead.

## Why this is a data-structures problem, not just "search a list"

Returning *every* word that starts with a prefix is a range/enumeration query, not a single lookup.
The natural structures for single-word lookup (hash set) cannot enumerate a prefix family
efficiently. The structure must therefore be organised *by prefix* from the start — which is
exactly what a trie does (Section 3).

## Input rules (assumptions made explicit)

One cleaning function (`_clean_word`) normalises every input before it touches the trie, so all
operations behave identically:

- Leading/trailing spaces removed; upper case folded to lower case ("APPLE" = "apple").
- Runs of internal spaces collapse to one space, so phrases such as `new york` can be stored.
- Only letters, spaces, hyphens and apostrophes are accepted ("well-known", "don't"). Digits and symbols ("abc123", "hello!") are rejected.
- Empty or whitespace-only input is rejected: `insert` returns False, `search`/`starts_with` return False, suggestions return an empty list.
- Non-string input (None, numbers) is rejected the same way instead of raising an exception.

# Algorithm Selection and Justification

Four candidate approaches were compared. Let *N* = number of stored words, *m* = length of the
typed prefix/word, and *k* = number of matching words.

| Approach | Prefix query | Insert | Memory | Verdict |
|---|---|---|---|---|
| Scan every word and test startswith | O(N x m) every keystroke | O(1) append | O(total characters) | Lookup grows with the dictionary; at 1,00,000 words every keystroke inspects 1,00,000 words. |
| Sorted array + binary search | O(m log N + k) | O(N) shifting | O(total characters) | Lookup fine, but inserting a new term is expensive and the array must stay sorted. |
| Hash map from every prefix to its words | O(m) bucket fetch | O(m) buckets updated | Very high: every word copied under each of its prefixes | Fast lookup bought with huge duplicated memory. |
| **Trie (chosen)** | **O(m + k log k)** | **O(m)** | One node per distinct prefix character | Predictable lookup based only on query length, cheap inserts, natural frequency ranking. |

**Proper justification (as required by the case study):** a trie shares common prefixes, so
"apple", "apply" and "application" share the path a-p-p-l instead of storing it three times, and
lookup follows one edge per typed character. The time is therefore predictable from the *query
length alone* and does not depend on how large the dictionary has grown. Insertion is symmetric —
it only creates the nodes for the part of the word that is not already shared. No other candidate
gives O(m) insert, O(m) prefix check, and direct enumeration of a prefix family at the same time.

The price is memory per node, analysed honestly in Section 10. For a teaching implementation in
Python that price is acceptable; production systems use compressed tries to reduce it (Section 11).

# The Trie Data Structure — Explained Simply

Imagine every word written as a path of letter-boxes starting from a common entrance (the **root**).
Words that begin alike walk together for as long as they are alike, then branch off. Figure 1 stores
*car, card, care, cat*: the path c-a is shared by all four words, and the node for "r" is both a
branch point (d/e below it) and the end of the word "car".

![Trie for car, card, care, cat. A double-ring node ends a stored word. The shared prefix "ca" exists only once.](screenshots/trie_diagram.png){width=92%}

| Node field | What it holds | Why it is needed |
|---|---|---|
| `children` (dict) | Next character to child node | Following one character is a single dictionary lookup. A dict stores only characters that actually occur, unlike a fixed 26-slot array. |
| `is_end_of_word` (bool) | True when a word ends exactly here | Separates a *word* from a mere *prefix*: the node for "appl" exists but does not end a word, so `search("appl")` is False. |
| `frequency` (int) | Insertions of the word ending here | Ranks suggestions: the most frequently inserted/searched word is offered first. |
| `word_count` (int) | Distinct words passing through this node | Makes `count_with_prefix` O(m): the counter at the prefix node *is* the answer, no subtree walk needed. |

Walking an example — `get_suggestions("car")` on Figure 1:

- Start at the root; follow "c", then "a", then "r" (3 dictionary lookups = O(m), m = 3).
- The "r" node ends the word "car" (frequency recorded there) and has children "d" and "e".
- Walk the whole subtree below "r": collect car, card, care.
- Sort by frequency descending (alphabetical tie-break) and return the top entries.

Walking an example — `search("appl")` when only "apple" is stored: following a-p-p-l succeeds, but
that node is not the end of any word, so the answer is **False** — while `starts_with("appl")`
answers **True** because the path exists. This one flag is the whole difference between the two
required operations.

# Design of the Implementation

## File and class map

| File / class | Responsibility |
|---|---|
| `autocomplete_trie.py` | The deliverable program: TrieNode, AutocompleteTrie, input cleaning, sample dictionary, --demo script and interactive menu. |
| `TrieNode` | One character of the trie (fields above). Uses `__slots__` so each node carries no per-instance dictionary. |
| `AutocompleteTrie` | Owns the root and counters (distinct words, total insertions, node count). Implements insert, search, starts_with, suggestions, count, delete, statistics. |
| `_clean_word(text)` | The single validation/normalisation gate from Section 1.5. Every public method funnels through it. |
| `_find_node(cleaned)` | Private helper: walks the cleaned text from the root, returning the node or None. search, starts_with, count and suggestions all reuse it — one correct walk, four features. |
| `test_autocomplete.py` | 28 unit tests (Section 8). |
| `make_screenshots.py`, `make_diagram.py` | Regenerate Figure 1 and every terminal screenshot from real runs on this machine. |
| `generate_report.py` | Regenerates the companion reportlab-based PDF report (this Markdown file is the primary documentation source). |

## How each operation works

**insert(word)** — 1) clean the word (reject if unusable). 2) Ask `search` whether this distinct
word already exists, because the per-node word counters only change for a *new* distinct word.
3) Walk/create one node per character, incrementing counters along the path for a new word.
4) Mark the final node as a word-end and increment its frequency. Re-inserting "apple" therefore
costs the same walk but changes only one counter — no duplicate word is ever created.

```python
def insert(self, word: str) -> bool:
    cleaned = _clean_word(word)
    if not cleaned:
        return False

    is_new_word = not self.search(cleaned)

    node = self.root
    if is_new_word:
        node.word_count += 1
    for character in cleaned:
        child = node.children.get(character)
        if child is None:                       # path does not exist yet
            child = TrieNode()
            node.children[character] = child
            self.node_count += 1
        node = child
        if is_new_word:
            node.word_count += 1

    node.is_end_of_word = True
    node.frequency += 1
    self.total_insertions += 1
    if is_new_word:
        self.total_words += 1
    return True
```

**search(word)** — clean, walk with `_find_node`, answer
`node is not None and node.is_end_of_word`. **starts_with(prefix)** — clean, walk, answer
`node is not None` (the end-of-word flag is irrelevant). The two operations differ by exactly that
one test, which is why the "appl" example in Section 3 behaves as it does.

**get_suggestions(prefix, limit)** — clean, walk to the prefix node, then a depth-first walk
(`_collect_words`) of its subtree collecting every word-end as (word, frequency). The list is sorted
by (-frequency, word) — most popular first, alphabetical tie-break so results are deterministic —
and truncated to *limit*.

**delete(word)** — walk to the word remembering the path; decrement its frequency. If the frequency
is still positive the word stays. Only when it reaches zero is the word-end flag cleared, the
distinct-word counters on the path decremented, and useless leaf nodes pruned on the way back to
the root (a node is pruned only when no word ends there and it has no children).

**count_with_prefix(prefix)** — walk to the prefix node and read its `word_count`: O(m), no
enumeration.

# Source Structure and How to Run

## Source structure

The program is a single self-contained file (Python 3, standard library only — nothing to install)
so it runs anywhere with one command. Function names in the file map to the case-study operations
as follows: `insert` → insert, `search` → search, `starts_with` → startsWith (Python snake_case).
Extra operations (`count_with_prefix`, `delete`, `get_statistics`) support the frequency, memory
and testing objectives.

| Component | Role |
|---|---|
| `TrieNode` | Node fields + `__slots__` (see Section 3). |
| `_clean_word` | Normalisation and rejection rules (Section 1.5). |
| `AutocompleteTrie.insert / search / starts_with` | The three required operations (Section 4.2). |
| `get_suggestions + _collect_words` | Frequency-ranked prefix matches. |
| `count_with_prefix / frequency_of / get_statistics` | Counts and the measurements used in Sections 9-10. |
| `delete` | One-occurrence removal with node pruning. |
| `build_sample_trie + run_demo` | 26-word sample dictionary with realistic frequencies; scripted 8-step demonstration. |
| `run_interactive_menu + main` | Menu-driven terminal program; the `--demo` flag selects the scripted run. |

The complete core listing (TrieNode through AutocompleteTrie) is reproduced in Appendix A,
extracted mechanically from `autocomplete_trie.py`, so the printed code can never drift from the
tested code.

## How to run

- **Prerequisite:** Python 3 on PATH (developed and tested on Python 3.14). No packages are required — only the standard library is used.
- **Step 1:** open a terminal in the project folder and run the scripted demonstration (below).
- **Step 2:** run without `--demo` for the interactive menu: insert, search, startsWith, suggestions, delete, statistics. The sample dictionary is pre-loaded.
- **Step 3:** run the unit tests.
- **Optional:** re-capture every screenshot from real runs, or rebuild this documentation from this Markdown file (Appendix B).

```bash
# Scripted demonstration of every operation
python3 autocomplete_trie.py --demo

# Interactive menu (sample dictionary is pre-loaded)
python3 autocomplete_trie.py

# All 28 unit tests
python3 -m unittest test_autocomplete -v
```

![Environment check in a real Terminal.app window — Python version, syntax compilation of both source files, and the project Python files.](screenshots/01_setup.png){width=100%}

A quick programming example:

```python
from autocomplete_trie import AutocompleteTrie

trie = AutocompleteTrie()
trie.insert("apple")
trie.insert("apple")      # frequency of "apple" is now 2
trie.insert("apply")

print(trie.search("apple"))         # True  (exact word exists)
print(trie.search("appl"))          # False (prefix only, not a word)
print(trie.starts_with("app"))      # True
print(trie.get_suggestions("app"))  # [('apple', 2), ('apply', 1)]
```

# Output and Demonstration (Terminal Screenshots)

Every screenshot in this section is a genuine photograph of a real Terminal.app window on this
Mac, taken with macOS `screencapture` while the actual commands below were running in a real zsh
shell (see `make_screenshots.py`). Nothing is rendered or mocked up: the window chrome, shell
prompt, login banner and colours are this machine's own. The matching `.txt` files beside the
`.png` files in `screenshots/` contain the exact text that was in each window. Figure 3 shows the
complete `--demo` run (steps 1-8) in a single window.

![Real Terminal.app screenshot — python3 autocomplete_trie.py --demo, steps 1-8: loading, exact search, startsWith, frequency-ranked suggestions, re-ranking, delete with pruning, invalid-input rejection, and the shared-prefix memory saving.](screenshots/02_demo.png){width=100%}

Reading the demo results:

- **Step 2** proves the end-of-word flag works: "appl" is *found as a path* but search answers False, while "app" (inserted as a word itself) answers True, and "APPLE" matches case-insensitively.
- **Step 4** shows the ranking contract: for prefix "app" the order is apple (12), app (8), application (5), apply (4) — frequency first.
- **Step 5** proves ranking is live data, not a fixed order: 15 extra insertions of "career" move it from last to first under prefix "ca".
- **Step 6** proves delete semantics: one delete only lowers cat's frequency (13 to 12, word stays); after the last occurrence the word is gone, `starts_with("cat")` is False, and node count drops 86 to 85 (the orphaned "t" node is pruned) while "ca" still matches other words.
- **Step 7** proves robustness: empty and digit-containing input are rejected (False), suggestions for an empty prefix are an empty list.
- **Step 8** previews Section 10: the 26 sample words have 133 characters in total, but the trie needs only 84 letter nodes (root excluded) because prefixes are shared — a 36.8% saving even on this tiny dictionary.

![Real Terminal.app screenshot — interactive menu session driven by the expect script run_interactive_demo.exp: choice 4 with prefix "app" returns frequency-ranked suggestions, choice 2 searches "apple" (True), choice 0 exits cleanly.](screenshots/03_interactive.png){width=100%}

The interactive screenshot also shows expect's own `spawn` line, which is how the keystrokes were
fed into the menu; the menu interaction itself is the real program running in the real shell. The
remaining menu options (insert, startsWith, delete, statistics) are exercised by the demo in
Figure 3 and by the unit tests.

Typical input/output examples (also asserted by the unit tests):

| Input | Output | Why |
|---|---|---|
| insert('apple') x2, insert('apply') | True each time | Second "apple" insertion only raises frequency to 2. |
| search('appl') | False | Path exists, but no word ends there. |
| starts_with('appl') | True | Stored words do begin with "appl". |
| get_suggestions('app') | [('apple', 2), ('apply', 1)] | Both matches, ranked by frequency. |
| get_suggestions('zebra') | an empty list | No stored word has that prefix. |
| insert('abc123') | False | Digits rejected by the cleaning rules. |
| insert('New York') then search('new york') | True / True | Case folded; phrases with spaces are supported. |

# Testing and Validation

The test file `test_autocomplete.py` contains **28 unit tests** grouped by the validation the case
study demands: normal cases, boundary cases, invalid/edge input, delete behaviour, and a
large-input case whose answers are verified against an independent brute-force linear scan (so the
trie is checked against a second, obviously-correct method rather than against itself).

| Group | Cases covered (examples) | Expected behaviour |
|---|---|---|
| Normal: insert and search | Inserted words found; uninserted words not found; prefix "appl" is not a word; case-insensitive search; duplicate insert raises only frequency; space/hyphen/apostrophe words ("new york", "well-known", "don't"). | search is True exactly for stored words; length counts distinct words only. |
| Normal: starts_with and count | Existing prefixes "a", "app", "appl"; prefix equal to a full word; counts for "app" = 2 distinct words even after duplicate inserts. | starts_with True iff the path exists; count counts distinct words, not insertions. |
| Normal: suggestions and frequency | Ranking apple(9) above application(5) above apply(3); equal-frequency ties alphabetical (can, car, cat); full word is its own suggestion; default and oversized limits; sample-trie "app" result. | Order is (-frequency, word); limit respected; no match gives an empty list. |
| Boundary | Empty and whitespace-only input for every operation; single-character word "a" (coexists with "apple", count("a") = 2); prefix longer than any word ("applepie"); limit 0 and negative limits. | Rejected gracefully (False / empty / 0), never an exception; limits below 1 return an empty list. |
| Invalid input | None and integer input to insert/search/starts_with/suggestions; digits and symbols ("abc123", "hello!", "word@example"). | All rejected: insert False, search/starts_with False, suggestions empty. |
| Delete | Delete one of several occurrences (word stays, frequency drops); delete last occurrence (word gone, shorter word "app" and longer matches survive); full prune returns node count to 1 (root only); deleting missing/prefix-only words. | True iff the word was present; pruning only removes nodes no word needs. |
| Large input | 1,680 generated distinct words inserted; sampled words all found; for prefixes "a", "ba", "car", "en", "str", "zz" the trie result (words and counts) must equal a brute-force filter of the word list. | Exact equality with brute force — correctness at scale, not just speed. |

Recorded large-input result from the captured test run (Figure 5):
`[large-input] inserted 1680 distinct words in 3.7 ms; trie nodes = 2510`.

![Real Terminal.app screenshot — python3 -m unittest test_autocomplete -v: all 28 tests pass, ending with "Ran 28 tests ... OK".](screenshots/04_tests.png){width=100%}

# Time Complexity Analysis and Measured Performance

Notation: *m* = length of the word/prefix, *k* = number of stored words beginning with the prefix
(matches in the subtree), *N* = number of distinct words, *L* = total stored characters. Each trie
step is one dictionary lookup, treated as O(1).

| Operation | Time | Extra space | Reason |
|---|---|---|---|
| `insert(word)` | O(m) | O(m) worst case | One edge per character; only the missing suffix creates nodes. The preliminary search for "new distinct word" is a second O(m) walk — still O(m). |
| `search(word)` | O(m) | O(1) | One walk + one flag test. Independent of N. |
| `starts_with(prefix)` | O(m) | O(1) | One walk; the path either survives or it does not. |
| `count_with_prefix(prefix)` | O(m) | O(1) | One walk, then read the counter stored at that node. |
| `get_suggestions(prefix)` | O(m + k log k) | O(k) | Walk m edges, visit every match in the subtree (k words), sort them by (-frequency, word). The k term is unavoidable: k answers must be produced. |
| `delete(word)` | O(m) | O(m) path list | Walk down remembering the path, then walk back pruning. |
| Whole structure | — | O(number of trie nodes) | At most one node per character of every word (L + 1); usually far less because prefixes are shared (Section 10). |

**Measured performance** (live benchmark on the development machine, Python 3.14; corpus = 17,160
generated distinct words):

| Measurement | Result |
|---|---|
| Insert all corpus words | 24.6 ms (17,160 words, 23,261 trie nodes created) |
| 200 prefix-suggestion queries (limit 5, avg 86 matches each) | Trie: 4.5 ms \| Linear scan over all words: 51.6 ms \| **Speedup about 11.5x** |
| 3,540 exact searches (repeated sample) | 1.9 ms total — each search is a short walk, not a scan |

How to interpret this honestly: the linear baseline must inspect every word for every query, so its
cost grows with N, while the trie walk grows only with the prefix. The measured gap at about 17k
words therefore widens as the dictionary grows. Note also that suggestions deliberately collect the
whole matching subtree before ranking; a production variant would keep only a top-k heap during
collection (Section 11).

# Space Complexity and Memory Trade-offs

**The saving (structure level).** Storing the 17,160 corpus words separately needs 97,800
characters. The trie needs 23,261 nodes (including the root) because every shared prefix is stored
once — that is **76.2% fewer stored units**. The effect is visible even on the 26-word sample
dictionary (Section 7, Step 8: 133 characters collapse to 84 letter nodes, a 36.8% saving with far
less prefix sharing than real text). The more alike the words, the larger the saving.

**The cost (bytes level) — stated honestly.** In Python each node is an object plus a dictionary,
roughly 185 bytes measured here (trie total approx. 4.30 MB vs approx. 0.94 MB for a Python list of
the same strings). So in a Python implementation the *byte* saving can be negative even though the
*unit* saving is large: prefix sharing removes redundant characters, but Python object overhead per
node outweighs the few characters saved per word. This is a property of the implementation
language, not of the trie idea — a C++ node holding a small sorted edge vector or a
child/sibling index pair costs tens of bytes, not hundreds.

| Design choice | Memory effect | Speed effect |
|---|---|---|
| Dict of children (chosen) | Only edges that occur are stored; cost is hash-table overhead per node. | Child lookup O(1) average; alphabet size does not matter. |
| Fixed 26-slot child array per node | 26 pointers on *every* node — for sparse nodes almost all slots are empty. Better in C++ (null pointers are cheap); wasteful in Python. | Child access is a single array index — marginally faster, at the memory price above. |
| Sorted edge list / double-array (production) | Most compact; edges stored once in flat arrays. | Child lookup needs a short scan/binary search over few edges; excellent cache behaviour. |
| `__slots__` on TrieNode (used) | Removes the per-instance `__dict__` from every node — a large saving at 10,000s to 1,000,000s of nodes. | Slightly faster attribute access; no behavioural downside here. |
| Radix / compressed trie (future work) | Chains with no branching collapse into one node holding a string — removes most remaining nodes. | Comparisons skip whole chunks; insert/delete slightly more intricate. |

**Worst vs typical case:** with no shared prefixes the trie degenerates to L + 1 nodes (plus
per-node overhead) — never worse asymptotically than storing the text, but with a larger constant
in Python. With natural language, common prefixes ("un-", "re-", common endings) make the node
count far smaller than L. Deleting prunes orphaned nodes, so memory also shrinks when words are
removed (Section 7, Step 6).

# Limitations and Future Improvements

- **Fixed, simple alphabet:** digits and symbols are rejected by design. A production service would parameterise the allowed character set (product codes, numbers) instead of hard-coding letters/spaces/hyphen/apostrophe.
- **Suggestions collect the whole subtree** before sorting (O(k log k)). For a very common prefix with lakhs of matches this is wasteful when only 5 are shown; a bounded top-k heap would keep only the best *limit* candidates.
- **No fuzzy matching:** "aple" finds nothing. Real autocomplete adds edit-distance/typo tolerance or phonetic matching.
- **Frequency is a plain counter:** no recency decay, no per-user personalisation, no query-log weighting beyond insert counts.
- **In-memory only:** the dictionary is rebuilt each run (a 26-word sample here). Persistence (serialising the trie) and concurrent readers/writers are production concerns.
- **Recursion in subtree collection** is bounded by the longest word length — fine for words, but an iterative stack would be safer for pathologically long tokens.
- **Unicode normalisation:** Python's `isalpha` accepts accented letters, but canonically-equivalent spellings (composed vs decomposed accents) are different character sequences to the trie; a production system would apply unicodedata normalisation first.
- **Future work:** radix compression, top-k collection, persistent storage, and ranking from real search logs — in that order of payoff.

# Demonstration / Presentation Summary

A ready-to-present 6-slide outline with a 2-minute spoken script and viva answers is saved
separately as `PRESENTATION.md`. In short:

| Slide | Content |
|---|---|
| 1. Title | Case Study 27 — Search Autocomplete Index (fill in name/register number). |
| 2. Problem | Suggestions per keystroke over a large, growing dictionary; scanning is too slow. |
| 3. Model | Trie diagram (Figure 1): shared prefixes, end-of-word flag, frequency counters. |
| 4. Justification | Comparison table (Section 2): trie gives O(m) insert/prefix-check and predictable O(m + k log k) suggestions. |
| 5. Live demo | Run `python3 autocomplete_trie.py --demo` (Figure 3), then one live menu query. |
| 6. Cost and limits | Complexity table, memory trade-off (Section 10), limitations and future work (Section 11). |

One-sentence demonstration of the key idea: *typing "app" walks three edges — the time depends on
the three letters typed, not on how many words the service stores — and the word-end frequencies
let us offer apple before apply.*

# Conclusion and Objective Mapping

| Case-study objective | Where it is satisfied |
|---|---|
| Understand the real-world problem; convert it into a computational model | Section 1: per-keystroke prefix enumeration formalised over a word set W with frequencies f(w). |
| Select and implement the specified data structure (Trie) | Sections 2-5: justification against three alternatives; working AutocompleteTrie in `autocomplete_trie.py`. |
| Implement insert, search, startsWith | Section 4.2 and Appendix A; demonstrated in Figures 3-4. |
| Store word frequency; return prefix matches ranked by it | frequency field per word-end node; `get_suggestions` returns (word, frequency) pairs sorted by (-frequency, word) — Figures 3-4, Step 5. |
| Test with normal, boundary and large-input cases | Section 8: 28 unit tests including empty/invalid input and a 1,680-word brute-force-verified large case (Figure 5). |
| Analyse time and space complexity, including limitations | Sections 9-11, with live measurements (Section 9) rather than assertions alone. |
| Analyse memory trade-offs | Section 10: 76% fewer stored units at 17k words vs measured Python per-node byte overhead, mitigations and production alternatives. |
| Deliverables: analysis, code, I/O examples, tests, complexity, demonstration | This document (Sections 1-14), `autocomplete_trie.py`, `test_autocomplete.py`, `screenshots/` folder, `PRESENTATION.md`. |

In one line: the trie turns "find every word with this prefix" from a scan of the whole dictionary
into a walk of length *m* plus the matches themselves, stores each shared prefix once, and uses
per-word frequencies to rank the suggestions — at the honest price of per-node memory, quantified
in Section 10.

# References

[1] T. H. Cormen, C. E. Leiserson, R. L. Rivest and C. Stein, *Introduction to Algorithms*,
MIT Press — tries and string-matching data structures.

[2] R. Sedgewick and K. Wayne, *Algorithms*, 4th edition, Addison-Wesley, Section 5.1 (Tries) —
node fields, insert/search and prefix operations used as the design reference in Section 3.

[3] LeetCode, *208. Implement Trie (Prefix Tree)* — the insert / search / startsWith specification
adopted by this case study.

[4] Python Software Foundation, *Python 3 Documentation* — dictionaries, `__slots__` and the
standard library modules used by this implementation.

# Appendix A — Core Source Code Listing

Extracted mechanically from `autocomplete_trie.py` (TrieNode, input cleaning, and the full
AutocompleteTrie class), so the printed code can never drift from the tested code. The file also
contains the sample dictionary, the `--demo` script and the interactive menu exercised in
Section 7. Run `python3 autocomplete_trie.py --demo` to reproduce Figure 3 exactly.

```python
class TrieNode:
    """A single node of the trie. Each node holds ONE character.

    Attributes
    ----------
    children : dict
        Maps the next character to the child node for that character.
        A dictionary is used (instead of a fixed 26-slot array) so the
        trie only uses memory for characters that actually occur.
    is_end_of_word : bool
        True when a stored word ends exactly at this node.
    frequency : int
        How many times the word ending here has been inserted.
        Suggestions are ranked by this number.
    word_count : int
        How many *distinct* stored words pass through this node
        (including a word ending here).  This makes
        count_with_prefix() an O(prefix length) operation.
    """

    # __slots__ stops Python creating a __dict__ per node, which saves
    # a large amount of memory when there are many thousands of nodes.
    __slots__ = ("children", "is_end_of_word", "frequency", "word_count")

    def __init__(self) -> None:
        self.children: dict[str, "TrieNode"] = {}
        self.is_end_of_word = False
        self.frequency = 0
        self.word_count = 0


# ----------------------------------------------------------------------
# Text cleaning - one rule used by every public method
# ----------------------------------------------------------------------


def _clean_word(text) -> str:
    """Normalise user input, or return "" if the input is not usable.

    Rules (kept deliberately simple and documented):
      * leading/trailing spaces are removed;
      * upper-case letters are folded to lower case ("Apple" -> "apple");
      * runs of internal spaces collapse to one space ("new  york"
        becomes "new york"), so phrases can be stored;
      * only letters, spaces, hyphens and apostrophes are allowed -
        digits and symbols make the input unusable ("abc123", "hi!");
      * empty / whitespace-only / non-string input becomes "".
    """
    if not isinstance(text, str):
        return ""
    cleaned = " ".join(text.strip().lower().split())
    if not cleaned:
        return ""
    for character in cleaned:
        if not (character.isalpha() or character in " -'"):
            return ""
    return cleaned


# ----------------------------------------------------------------------
# The autocomplete trie
# ----------------------------------------------------------------------


class AutocompleteTrie:
    """Stores words and answers prefix queries quickly."""

    def __init__(self) -> None:
        self.root = TrieNode()      # the root represents "" (empty prefix)
        self.total_words = 0        # distinct words stored
        self.total_insertions = 0   # every insert() call, incl. repeats
        self.node_count = 1         # the root node

    # -- internal helper ------------------------------------------------

    def _find_node(self, cleaned_text: str):
        """Walk from the root following cleaned_text letter by letter.

        Returns the node reached, or None if the path dies before the
        text is used up (meaning no stored word has this prefix).
        Runs in O(len(cleaned_text)) time.
        """
        node = self.root
        for character in cleaned_text:
            node = node.children.get(character)
            if node is None:
                return None
        return node

    # -- required operation 1: insert -----------------------------------

    def insert(self, word: str) -> bool:
        """Insert one occurrence of `word`. Returns True if accepted.

        Re-inserting an existing word does not create a new word; it
        only increases that word's frequency by one.
        """
        cleaned = _clean_word(word)
        if not cleaned:
            return False

        # Decide first whether this is a brand-new distinct word,
        # because the per-node distinct-word counters only change then.
        is_new_word = not self.search(cleaned)

        node = self.root
        if is_new_word:
            node.word_count += 1
        for character in cleaned:
            child = node.children.get(character)
            if child is None:                       # path does not exist yet
                child = TrieNode()
                node.children[character] = child
                self.node_count += 1
            node = child
            if is_new_word:
                node.word_count += 1

        node.is_end_of_word = True
        node.frequency += 1
        self.total_insertions += 1
        if is_new_word:
            self.total_words += 1
        return True

    # -- required operation 2: search -----------------------------------

    def search(self, word: str) -> bool:
        """Return True only if the exact word (not just a prefix) exists."""
        cleaned = _clean_word(word)
        if not cleaned:
            return False
        node = self._find_node(cleaned)
        return node is not None and node.is_end_of_word

    # -- required operation 3: startsWith -------------------------------

    def starts_with(self, prefix: str) -> bool:
        """Return True if any stored word begins with `prefix`."""
        cleaned = _clean_word(prefix)
        if not cleaned:
            return False
        return self._find_node(cleaned) is not None

    def __contains__(self, word: str) -> bool:
        return self.search(word)

    def __len__(self) -> int:
        return self.total_words

    # -- prefix information ---------------------------------------------

    def count_with_prefix(self, prefix: str) -> int:
        """Number of distinct stored words beginning with `prefix`."""
        cleaned = _clean_word(prefix)
        if not cleaned:
            return 0
        node = self._find_node(cleaned)
        return node.word_count if node is not None else 0

    def get_suggestions(self, prefix: str, limit: int = 5) -> list[tuple[str, int]]:
        """Words beginning with `prefix`, best first.

        Returns a list of (word, frequency) pairs sorted by frequency
        descending; ties are broken alphabetically so the output is
        deterministic.  At most `limit` pairs are returned.
        An empty/invalid prefix or a limit below 1 returns [].
        """
        cleaned = _clean_word(prefix)
        if not cleaned or limit < 1:
            return []
        start_node = self._find_node(cleaned)
        if start_node is None:
            return []

        matches: list[tuple[str, int]] = []
        self._collect_words(start_node, cleaned, matches)
        matches.sort(key=lambda item: (-item[1], item[0]))
        return matches[:limit]

    def _collect_words(self, node: TrieNode, current_word: str,
                       results: list[tuple[str, int]]) -> None:
        """Depth-first walk of the subtree under `node`, recording
        every node that ends a stored word."""
        if node.is_end_of_word:
            results.append((current_word, node.frequency))
        for character, child in node.children.items():
            self._collect_words(child, current_word + character, results)

    # -- delete -----------------------------------------------------------

    def delete(self, word: str) -> bool:
        """Remove ONE occurrence of `word`.

        Returns True if the word was present.  If its frequency is
        still above zero after deletion the word stays stored;
        otherwise the word is removed and nodes that are no longer
        needed (no word ends there and no children remain) are pruned,
        which also reduces memory use.
        """
        cleaned = _clean_word(word)
        if not cleaned:
            return False

        # Walk to the word, remembering the path for the way back.
        path = [self.root]
        node = self.root
        for character in cleaned:
            node = node.children.get(character)
            if node is None:
                return False
            path.append(node)
        if not node.is_end_of_word:
            return False

        node.frequency -= 1
        self.total_insertions -= 1
        if node.frequency > 0:
            return True                     # word still stored

        # Frequency reached zero: the word itself is removed.
        node.is_end_of_word = False
        self.total_words -= 1
        for path_node in path:
            path_node.word_count -= 1

        # Prune useless nodes from the leaf back towards the root.
        for depth in range(len(cleaned), 0, -1):
            parent = path[depth - 1]
            current = path[depth]
            if current.is_end_of_word or current.children:
                break                       # still needed by another word
            del parent.children[cleaned[depth - 1]]
            self.node_count -= 1
        return True

    # -- statistics (used for the memory trade-off discussion) ----------

    def get_statistics(self) -> dict:
        """Return simple facts about the current contents of the trie."""
        return {
            "distinct_words": self.total_words,
            "total_insertions": self.total_insertions,
            "total_nodes": self.node_count,
            "root_children": len(self.root.children),
        }

    def frequency_of(self, word: str) -> int:
        """How many times `word` was inserted (0 if not stored)."""
        cleaned = _clean_word(word)
        if not cleaned:
            return 0
        node = self._find_node(cleaned)
        if node is None or not node.is_end_of_word:
            return 0
        return node.frequency
```

# Appendix B — Project Files and Regeneration Commands

| File | Purpose |
|---|---|
| `autocomplete_trie.py` | Implementation + demo + interactive menu (the graded source code). |
| `test_autocomplete.py` | 28 unit tests: normal, boundary, invalid, delete, large-input. |
| `CaseStudy27_Documentation.md` | This documentation source (Markdown). |
| `CaseStudy27_Documentation.pdf` | This documentation as PDF, generated from the Markdown file. |
| `CaseStudy27_Search_Autocomplete_Index.pdf` | Companion report produced by `generate_report.py` from the same code and measurements. |
| `README.md` | Quick-start and summary for whoever opens the folder first. |
| `PRESENTATION.md` | 6-slide outline, 2-minute script, viva Q&A (Section 12). |
| `screenshots/*.png` + `*.txt` | Genuine Terminal.app screenshots (Figures 2-5) and their window-contents text; `trie_diagram.png` (Figure 1). |
| `make_screenshots.py` | Re-captures Figures 2-5: real Terminal.app windows photographed with `screencapture`. |
| `make_diagram.py` | Re-draws Figure 1. |
| `run_interactive_demo.exp` | Expect script driving the interactive session in Figure 4 (generated by `make_screenshots.py`). |
| `generate_report.py` | Regenerates the companion PDF report with fresh benchmark measurements. |

Regeneration commands:

```bash
python3 make_diagram.py          # Figure 1
python3 make_screenshots.py    # Figures 2-5 (real Terminal screenshots)
python3 -m unittest test_autocomplete -v   # 28 tests

# This documentation (Markdown -> PDF, syntax-highlighted code, no CSS):
pandoc CaseStudy27_Documentation.md \
  -o CaseStudy27_Documentation.pdf \
  --pdf-engine=typst --toc --toc-depth=3 --number-sections \
  -V fontsize=11pt -V papersize=a4
```

*End of documentation.*
