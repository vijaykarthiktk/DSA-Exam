"""
Tests for Case Study No. 27 - Search Autocomplete Index.

Run with either:
    python3 -m unittest test_autocomplete -v
    python3 test_autocomplete.py

The tests are grouped into:
  * normal cases          - everyday insert / search / prefix behaviour
  * boundary cases        - empty input, prefix == whole word, limits
  * edge / invalid cases  - wrong types, digits, symbols, casing
  * delete behaviour
  * large-input case      - thousands of generated words, checked
                            against a brute-force (linear scan) answer
"""

import time
import unittest

from autocomplete_trie import AutocompleteTrie, build_sample_trie


class TestInsertAndSearch(unittest.TestCase):
    """Normal cases: storing words and finding them again."""

    def setUp(self):
        self.trie = AutocompleteTrie()
        for word in ("apple", "apply", "application", "banana", "cat"):
            self.assertTrue(self.trie.insert(word))

    def test_inserted_words_are_found(self):
        for word in ("apple", "apply", "application", "banana", "cat"):
            self.assertTrue(self.trie.search(word), word)

    def test_uninserted_word_is_not_found(self):
        self.assertFalse(self.trie.search("apples"))
        self.assertFalse(self.trie.search("dog"))

    def test_prefix_is_not_an_exact_word(self):
        # "appl" is a prefix of stored words but was never inserted itself.
        self.assertFalse(self.trie.search("appl"))

    def test_search_is_case_insensitive(self):
        self.assertTrue(self.trie.search("APPLE"))
        self.assertTrue(self.trie.search("Apple"))

    def test_inserting_duplicate_only_increases_frequency(self):
        self.trie.insert("apple")
        self.trie.insert("apple")
        self.assertEqual(self.trie.frequency_of("apple"), 3)
        self.assertEqual(len(self.trie), 5)          # still 5 distinct words
        self.assertEqual(self.trie.total_insertions, 7)

    def test_words_with_space_hyphen_apostrophe(self):
        self.assertTrue(self.trie.insert("new york"))
        self.assertTrue(self.trie.insert("well-known"))
        self.assertTrue(self.trie.insert("don't"))
        self.assertTrue(self.trie.search("New York"))
        self.assertTrue(self.trie.search("well-known"))
        self.assertTrue(self.trie.search("don't"))


class TestStartsWith(unittest.TestCase):
    """starts_with(prefix): does any stored word begin with the prefix?"""

    def setUp(self):
        self.trie = AutocompleteTrie()
        for word in ("apple", "apply", "banana"):
            self.trie.insert(word)

    def test_existing_prefixes(self):
        self.assertTrue(self.trie.starts_with("a"))
        self.assertTrue(self.trie.starts_with("app"))
        self.assertTrue(self.trie.starts_with("appl"))

    def test_prefix_equal_to_full_word(self):
        self.assertTrue(self.trie.starts_with("apple"))

    def test_missing_prefixes(self):
        self.assertFalse(self.trie.starts_with("apples"))  # longer than word
        self.assertFalse(self.trie.starts_with("zebra"))
        self.assertFalse(self.trie.starts_with("bpple"))

    def test_count_with_prefix(self):
        self.assertEqual(self.trie.count_with_prefix("app"), 2)
        self.assertEqual(self.trie.count_with_prefix("ban"), 1)
        self.assertEqual(self.trie.count_with_prefix("zzz"), 0)

    def test_count_counts_distinct_words_not_insertions(self):
        self.trie.insert("apple")
        self.trie.insert("apple")
        self.assertEqual(self.trie.count_with_prefix("app"), 2)


class TestSuggestionsAndFrequency(unittest.TestCase):
    """get_suggestions returns matches ranked by frequency."""

    def setUp(self):
        self.trie = AutocompleteTrie()
        for _ in range(3):
            self.trie.insert("apply")       # frequency 3
        for _ in range(9):
            self.trie.insert("apple")       # frequency 9
        for _ in range(5):
            self.trie.insert("application")  # frequency 5
        self.trie.insert("banana")

    def test_suggestions_ranked_by_frequency_descending(self):
        self.assertEqual(
            self.trie.get_suggestions("app"),
            [("apple", 9), ("application", 5), ("apply", 3)],
        )

    def test_equal_frequency_ties_broken_alphabetically(self):
        trie = AutocompleteTrie()
        trie.insert("cat")
        trie.insert("car")
        trie.insert("can")
        self.assertEqual(
            trie.get_suggestions("ca"),
            [("can", 1), ("car", 1), ("cat", 1)],
        )

    def test_full_word_is_its_own_suggestion(self):
        self.assertEqual(self.trie.get_suggestions("banana"), [("banana", 1)])

    def test_limit_is_respected(self):
        self.assertEqual(len(self.trie.get_suggestions("app", limit=2)), 2)
        self.assertEqual(len(self.trie.get_suggestions("app", limit=100)), 3)

    def test_no_match_returns_empty_list(self):
        self.assertEqual(self.trie.get_suggestions("zebra"), [])

    def test_sample_trie_app_suggestions(self):
        trie = build_sample_trie()
        self.assertEqual(
            trie.get_suggestions("app", limit=5),
            [("apple", 12), ("app", 8), ("application", 5), ("apply", 4)],
        )


class TestBoundaryAndInvalidInput(unittest.TestCase):
    """Boundary cases and invalid input must never crash the trie."""

    def setUp(self):
        self.trie = AutocompleteTrie()
        self.trie.insert("apple")

    def test_empty_and_whitespace_input(self):
        self.assertFalse(self.trie.insert(""))
        self.assertFalse(self.trie.insert("   "))
        self.assertFalse(self.trie.search(""))
        self.assertFalse(self.trie.starts_with(""))
        self.assertEqual(self.trie.get_suggestions("", limit=5), [])
        self.assertEqual(self.trie.count_with_prefix(""), 0)

    def test_non_string_input(self):
        self.assertFalse(self.trie.insert(None))
        self.assertFalse(self.trie.insert(123))
        self.assertFalse(self.trie.search(None))
        self.assertFalse(self.trie.starts_with(42))
        self.assertEqual(self.trie.get_suggestions(None), [])

    def test_digits_and_symbols_are_rejected(self):
        self.assertFalse(self.trie.insert("abc123"))
        self.assertFalse(self.trie.insert("hello!"))
        self.assertFalse(self.trie.insert("word@example"))
        self.assertFalse(self.trie.search("abc123"))

    def test_non_positive_limit(self):
        self.assertEqual(self.trie.get_suggestions("app", limit=0), [])
        self.assertEqual(self.trie.get_suggestions("app", limit=-3), [])

    def test_single_character_word_and_prefix(self):
        self.assertTrue(self.trie.insert("a"))
        self.assertTrue(self.trie.search("a"))
        self.assertTrue(self.trie.starts_with("a"))
        self.assertEqual(self.trie.count_with_prefix("a"), 2)  # "a", "apple"

    def test_prefix_longer_than_any_word(self):
        self.assertFalse(self.trie.starts_with("applepie"))
        self.assertEqual(self.trie.get_suggestions("applepie"), [])


class TestDelete(unittest.TestCase):
    """delete() removes one occurrence and prunes unused nodes."""

    def setUp(self):
        self.trie = AutocompleteTrie()
        self.trie.insert("app")
        self.trie.insert("apple")
        self.trie.insert("apple")

    def test_delete_one_of_several_occurrences_keeps_word(self):
        self.assertTrue(self.trie.delete("apple"))     # frequency 2 -> 1
        self.assertTrue(self.trie.search("apple"))
        self.assertEqual(self.trie.frequency_of("apple"), 1)

    def test_delete_last_occurrence_removes_word_only(self):
        self.trie.delete("apple")
        self.trie.delete("apple")                       # frequency -> 0
        self.assertFalse(self.trie.search("apple"))
        self.assertTrue(self.trie.search("app"))        # shorter word stays
        self.assertTrue(self.trie.starts_with("app"))

    def test_delete_prunes_nodes_and_updates_counts(self):
        nodes_before = self.trie.node_count
        self.trie.delete("app")
        self.trie.delete("apple")
        self.trie.delete("apple")
        self.assertEqual(len(self.trie), 0)
        self.assertFalse(self.trie.starts_with("app"))
        self.assertLess(self.trie.node_count, nodes_before)
        self.assertEqual(self.trie.node_count, 1)       # only the root remains

    def test_delete_missing_word(self):
        self.assertFalse(self.trie.delete("banana"))
        self.assertFalse(self.trie.delete(""))
        self.assertFalse(self.trie.delete("appl"))      # prefix, not a word


class TestLargeInput(unittest.TestCase):
    """Large input: thousands of generated words, verified against a
    brute-force linear scan so correctness does not depend on the trie."""

    def test_thousands_of_words_match_brute_force(self):
        beginnings = ["ab", "ac", "ba", "ca", "co", "de", "do", "en",
                      "fi", "gr", "ha", "ma", "no", "re", "st", "tr"]
        middles = ["a", "e", "i", "o", "an", "ar", "en", "on", "il", "ur"]
        endings = ["", "a", "e", "n", "r", "s", "t", "le", "on", "ing", "ity"]

        words = sorted({b + m + e for b in beginnings
                        for m in middles for e in endings})
        self.assertGreater(len(words), 1000)            # a genuinely large set

        trie = AutocompleteTrie()
        started = time.perf_counter()
        for word in words:
            trie.insert(word)
        insert_seconds = time.perf_counter() - started

        self.assertEqual(len(trie), len(words))

        # Every generated word must be found; a few non-words must not be.
        for word in words[::37]:
            self.assertTrue(trie.search(word), word)
        self.assertFalse(trie.search("qqqq"))
        self.assertFalse(trie.starts_with("qq"))

        # Trie suggestions must equal the brute-force answer.  All
        # frequencies are 1 here, so the expected order is alphabetical.
        for prefix in ("a", "ba", "car", "en", "str", "zz"):
            expected = sorted(w for w in words if w.startswith(prefix))
            got = [word for word, _ in trie.get_suggestions(prefix, limit=10000)]
            self.assertEqual(got, expected, prefix)
            self.assertEqual(trie.count_with_prefix(prefix), len(expected))

        # Generous guard against accidental quadratic behaviour; on a
        # normal machine this insertion finishes in well under a second.
        self.assertLess(insert_seconds, 10.0)
        print(f"\n[large-input] inserted {len(words)} distinct words "
              f"in {insert_seconds * 1000:.1f} ms; "
              f"trie nodes = {trie.node_count}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
