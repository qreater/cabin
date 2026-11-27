from cabin.text import apply_pronunciations, speakable, split_name


def test_speakable_strips_bold_and_keeps_first_paragraph():
    text = ("**Done.** The voice hook is set up and tested. It speaks the first line of each reply."
            "\n\nMore details.")
    assert speakable(text) == ("Done. The voice hook is set up and tested. "
                               "It speaks the first line of each reply.")


def test_speakable_stops_before_bullets():
    assert speakable("Niyas, the build passed.\n\n- a\n- b") == "Niyas, the build passed."


def test_speakable_strips_header():
    assert speakable("# Heading\n\nSecond para") == "Heading"


def test_speakable_drops_code_block():
    assert speakable("```\ncode\n```\nAfter code.") == "After code."


def test_speakable_empty():
    assert speakable("") == ""


def test_speakable_links_and_code_spans_and_sentence_cap():
    text = "Check [the docs](https://x.y) and `speak.py` now. " + "Long sentence here. " * 30
    expected = "Check the docs and speak.py now." + " Long sentence here." * 10
    assert speakable(text) == expected
    assert len(expected) == 232


def test_speakable_respects_max_chars_argument():
    text = "First sentence. Second sentence. Third sentence."
    assert speakable(text, max_chars=20) == "First sentence."


def test_split_name_hit():
    assert split_name("Niyas, the build passed.", "Niyas") == ("Niyas", "the build passed.")


def test_split_name_miss():
    assert split_name("The build passed.", "Niyas") is None


def test_split_name_empty_name():
    assert split_name("Niyas, hi", "") is None


def test_split_name_case_insensitive_and_leading_space():
    assert split_name("  niyas! done", "Niyas") == ("Niyas", "done")


def test_split_name_requires_punctuation_after_name():
    assert split_name("Niyas is here", "Niyas") is None


def test_apply_pronunciations_sequential_replace():
    table = {"nˈɪjəz": "nɪjˈɑːs", "ab": "c"}
    assert apply_pronunciations("hello nˈɪjəz ab", table) == "hello nɪjˈɑːs c"


def test_apply_pronunciations_empty_table():
    assert apply_pronunciations("abc", {}) == "abc"
