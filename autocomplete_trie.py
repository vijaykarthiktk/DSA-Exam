"""
Case Study No. 27: Search Autocomplete Index
=============================================
Data Structures and Algorithms - III  (Semester V, B.Tech CSE 2024-28)

A *Trie* (prefix tree) stores words letter by letter so that all words
sharing a prefix (for example "app" in apple / apply / application)
share the same path in the tree.  This makes prefix search take time
proportional only to the LENGTH OF THE PREFIX, not to the number of
words stored.

Public operations (the three required by the case study, plus extras):

    insert(word)                  store a word (frequency += 1)
    search(word)   -> bool        is this exact word stored?
    starts_with(prefix) -> bool   does any stored word begin with prefix?
    get_suggestions(prefix)       stored words beginning with prefix,
                                  ranked by frequency (highest first)
    count_with_prefix(prefix)     how many distinct words start with prefix?
    delete(word)                  remove one occurrence of a word

Run it:

    python3 autocomplete_trie.py           interactive menu
    python3 autocomplete_trie.py --demo    scripted demonstration

There are no external dependencies - only the Python standard library.
"""

import sys

# ----------------------------------------------------------------------
# One node of the trie
# ----------------------------------------------------------------------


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


# ----------------------------------------------------------------------
# Small built-in sample dictionary (word, times inserted)
# ----------------------------------------------------------------------

SAMPLE_WORDS_WITH_FREQUENCY = [
    ("apple", 12), ("app", 8), ("application", 5), ("apply", 4), ("apricot", 3),
    ("banana", 9), ("band", 6), ("bandana", 2),
    ("can", 10), ("car", 11), ("card", 4), ("care", 7), ("career", 3), ("cat", 13),
    ("dog", 9), ("door", 5), ("dove", 2),
    ("elephant", 6), ("energy", 4), ("engine", 5),
    ("fish", 7), ("fishing", 3),
    ("grape", 5), ("group", 4),
    ("house", 6), ("happy", 8),
]


def build_sample_trie() -> AutocompleteTrie:
    """Create a trie pre-loaded with the sample dictionary.

    Inserting a word `frequency` times is how its popularity is
    recorded - exactly as a real search service would count queries.
    """
    trie = AutocompleteTrie()
    for word, frequency in SAMPLE_WORDS_WITH_FREQUENCY:
        for _ in range(frequency):
            trie.insert(word)
    return trie


# ----------------------------------------------------------------------
# Scripted demonstration  (python3 autocomplete_trie.py --demo)
# ----------------------------------------------------------------------


def run_demo() -> None:
    print("=" * 64)
    print("CASE STUDY 27 - SEARCH AUTOCOMPLETE INDEX (TRIE DEMO)")
    print("=" * 64)

    trie = build_sample_trie()
    stats = trie.get_statistics()
    print(f"\n[Step 1] Loaded sample dictionary")
    print(f"  distinct words = {stats['distinct_words']}, "
          f"insertions = {stats['total_insertions']}, "
          f"trie nodes = {stats['total_nodes']}")

    print("\n[Step 2] Exact search  search(word)")
    for word in ("apple", "apples", "APPLE", "app", "appl"):
        print(f"  search({word!r:10}) -> {trie.search(word)}")

    print("\n[Step 3] Starts-with  starts_with(prefix)")
    for prefix in ("app", "ban", "zebra", ""):
        print(f"  starts_with({prefix!r:8}) -> {trie.starts_with(prefix)}")

    print("\n[Step 4] Suggestions for a prefix, ranked by frequency")
    for prefix in ("app", "car", "ba", "zebra"):
        print(f"  prefix {prefix!r}: {trie.get_suggestions(prefix, limit=5)}")
    print(f"  count_with_prefix('app') = {trie.count_with_prefix('app')} distinct words")

    print("\n[Step 5] Frequency changes the ranking")
    print(f"  before: {trie.get_suggestions('ca', limit=3)}")
    for _ in range(15):
        trie.insert("career")           # simulate many searches for 'career'
    print(f"  after inserting 'career' 15 more times: "
          f"{trie.get_suggestions('ca', limit=3)}")

    print("\n[Step 6] Delete removes one occurrence, then prunes nodes")
    nodes_before = trie.node_count
    print(f"  delete('cat') -> {trie.delete('cat')}   (frequency 13 -> 12, word stays)")
    for _ in range(12):
        trie.delete("cat")              # now the word itself is removed
    print(f"  search('cat') after all deletions -> {trie.search('cat')}")
    print(f"  starts_with('cat') -> {trie.starts_with('cat')}, "
          f"starts_with('ca') -> {trie.starts_with('ca')}")
    print(f"  trie nodes: {nodes_before} -> {trie.node_count} (unused nodes pruned)")

    print("\n[Step 7] Boundary / invalid input handling")
    print(f"  insert('')       -> {trie.insert('')}   (rejected)")
    print(f"  insert('abc123') -> {trie.insert('abc123')}   (digits rejected)")
    print(f"  insert('APPLE')  -> {trie.insert('APPLE')}   (case folded, frequency now "
          f"{trie.frequency_of('apple')})")
    print(f"  get_suggestions('') -> {trie.get_suggestions('')}")

    print("\n[Step 8] Memory: shared prefixes are stored once")
    distinct_words = [word for word, _ in SAMPLE_WORDS_WITH_FREQUENCY]
    total_characters = sum(len(word) for word in distinct_words)
    letter_nodes = trie.get_statistics()["total_nodes"] - 1   # excluding root
    saved = 100.0 * (total_characters - letter_nodes) / total_characters
    print(f"  sum of word lengths if stored separately = {total_characters} characters")
    print(f"  letter nodes in trie (shared prefixes merged) = {letter_nodes}")
    print(f"  characters saved by sharing prefixes = {saved:.1f}%")

    print("\nDemo finished. Run without --demo for the interactive menu.")


# ----------------------------------------------------------------------
# Interactive menu  (python3 autocomplete_trie.py)
# ----------------------------------------------------------------------

MENU = """
---------------- Autocomplete Menu ----------------
  1  Insert a word
  2  Search exact word
  3  Check prefix (startsWith)
  4  Get suggestions for a prefix
  5  Delete one occurrence of a word
  6  Show statistics
  0  Exit
---------------------------------------------------
"""


def run_interactive_menu() -> None:
    trie = build_sample_trie()
    print("=" * 64)
    print("CASE STUDY 27 - SEARCH AUTOCOMPLETE INDEX")
    print("A sample dictionary is already loaded. Choose an option.")
    print("=" * 64)

    while True:
        print(MENU)
        try:
            choice = input("Enter your choice: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting. Thank you!")
            return

        try:
            if choice == "1":
                word = input("Word to insert: ")
                if trie.insert(word):
                    print(f"Inserted '{_clean_word(word)}' "
                          f"(frequency now {trie.frequency_of(word)}).")
                else:
                    print("Rejected: use letters, spaces, hyphens or "
                          "apostrophes only (no digits/symbols).")
            elif choice == "2":
                word = input("Exact word to search: ")
                print(f"search('{word}') -> {trie.search(word)}")
            elif choice == "3":
                prefix = input("Prefix to check: ")
                print(f"starts_with('{prefix}') -> {trie.starts_with(prefix)}")
                print(f"distinct words with that prefix: "
                      f"{trie.count_with_prefix(prefix)}")
            elif choice == "4":
                prefix = input("Prefix for suggestions: ")
                suggestions = trie.get_suggestions(prefix, limit=5)
                if suggestions:
                    print("Suggestions (word, frequency), best first:")
                    for word, frequency in suggestions:
                        print(f"  {word}  (frequency {frequency})")
                else:
                    print("No stored word begins with that prefix.")
            elif choice == "5":
                word = input("Word to delete one occurrence of: ")
                if trie.delete(word):
                    print(f"Deleted one occurrence of '{_clean_word(word)}'. "
                          f"search now -> {trie.search(word)}")
                else:
                    print("That word is not stored.")
            elif choice == "6":
                stats = trie.get_statistics()
                print(f"Distinct words : {stats['distinct_words']}")
                print(f"Total insertions (incl. repeats): {stats['total_insertions']}")
                print(f"Trie nodes     : {stats['total_nodes']} (incl. root)")
                print(f"First letters  : {stats['root_children']}")
            elif choice == "0":
                print("Exiting. Thank you!")
                return
            else:
                print("Please enter a number from the menu (0-6).")
        except (EOFError, KeyboardInterrupt):
            print("\nExiting. Thank you!")
            return


def main() -> None:
    if "--demo" in sys.argv[1:]:
        run_demo()
    else:
        run_interactive_menu()


if __name__ == "__main__":
    main()
