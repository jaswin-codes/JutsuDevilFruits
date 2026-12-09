# Edge cases for sequence.py, stabilizer.py and combos.py. No webcam, no cv2.
import combos
from combos import MAX_COMBO_LENGTH, match_combo
from sequence import SequenceDetector
from stabilizer import SignStabilizer


def feed(stab, signs):
    return [stab.update(s) for s in signs]


def test_stabilizer_stays_silent_until_buffer_is_full():
    out = feed(SignStabilizer(10, 7), ["Tora"] * 9)
    assert out == [None] * 9
    assert SignStabilizer(10, 7).update("Tora") is None


def test_stabilizer_confirms_at_exactly_the_threshold():
    stab = SignStabilizer(10, 7)
    assert feed(stab, ["Tora"] * 7 + [None] * 3)[-1] == "Tora"
    stab.reset()
    assert feed(stab, ["Tora"] * 6 + [None] * 4)[-1] is None


def test_stabilizer_ignores_flicker_and_drops_when_sign_changes():
    stab = SignStabilizer(10, 7)
    assert feed(stab, ["Ushi"] * 10)[-1] == "Ushi"
    assert feed(stab, ["Inu", "Ushi", "Inu"])[-1] == "Ushi"   # 7 of 10 still Ushi
    out = feed(stab, ["Inu"] * 7)
    assert out[-1] == "Inu" and stab.confirmed_sign == "Inu"
    assert feed(stab, [None] * 10)[-1] is None and stab.confirmed_sign is None


def test_stabilizer_split_buffer_confirms_nothing():
    assert feed(SignStabilizer(10, 7), ["Ushi", "U"] * 5)[-1] is None


def test_stabilizer_reset_forgets_everything():
    stab = SignStabilizer(10, 7)
    feed(stab, ["Tora"] * 10)
    stab.reset()
    assert stab.confirmed_sign is None and len(stab.buffer) == 0
    assert stab.update("Tora") is None   # warming up again


def test_sequence_ignores_no_sign_and_holds():
    seq = SequenceDetector()
    assert seq.update(None, now=0.0) == []
    assert seq.update("", now=0.1) == []
    assert seq.update("Ne", now=0.2) == ["Ne"]
    assert seq.update(None, now=0.3) == ["Ne"]
    assert seq.update("Ne", now=0.4) == ["Ne"]   # same sign again is a hold, not a new sign


def test_sequence_keeps_only_the_last_max_length_signs():
    seq = SequenceDetector(max_length=3)
    for k, sign in enumerate(["Ne", "Ushi", "Tora", "U"]):
        out = seq.update(sign, now=k * 0.5)
    assert out == ["Ushi", "Tora", "U"]


def test_sequence_gap_equal_to_timeout_is_still_in_time():
    seq = SequenceDetector(timeout=2.0)
    seq.update("Ne", now=0.0)
    assert seq.update("Tora", now=2.0) == ["Ne", "Tora"]


def test_sequence_expires_when_the_same_sign_returns_after_a_long_gap():
    seq = SequenceDetector(timeout=2.0)
    seq.update("Ushi", now=0.0)
    assert seq.update("Ushi", now=10.0) == ["Ushi"]
    # the stale first Ushi must not count toward a combo
    assert seq.update("U", now=10.5) == ["Ushi", "U"]
    seq = SequenceDetector(timeout=2.0)
    seq.update("Ne", now=0.0)
    seq.update("Tora", now=0.5)
    assert seq.update("Tora", now=9.0) == ["Tora"]


def test_sequence_reset_clears_state():
    seq = SequenceDetector()
    seq.update("Ne", now=0.0)
    seq.reset()
    assert seq.update("Ne", now=100.0) == ["Ne"]   # a fresh Ne counts after reset


def test_match_combo_edges():
    assert match_combo([]) is None
    assert match_combo(["Gassho"])["effect"] == "rasengan"
    assert match_combo(["Ushi", "U"]) is None                  # partial combo
    assert match_combo(["Ne", "Tatsu", "Ne"])["effect"] == "substitution"
    assert match_combo(["Ushi", "U", "Saru", "Gassho"])["effect"] == "rasengan"   # latest combo wins
    assert match_combo(("Ushi", "U", "Saru"))["effect"] == "chidori"              # tuples work too
    assert match_combo(["Ushi", "U", "Saru", "Ne"]) is None    # must END with the combo
    assert match_combo(["Tora"] * 50) is None


def test_max_combo_length_is_the_longest_combo():
    assert MAX_COMBO_LENGTH == max(len(s) for s in combos.COMBOS)
    assert all(len(s) >= 1 for s in combos.COMBOS)
