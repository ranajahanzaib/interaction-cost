from interactioncost.features import FEATURE_NAMES, extract_features, feature_vector
from interactioncost.labels import label_conversation
from interactioncost.normalize import normalize_record, redact


def test_feature_extraction_is_consistent_and_initial_message_only():
    text = "Build a site. Include a contact form and dark mode."
    values = extract_features(text)
    assert list(values) == list(FEATURE_NAMES)
    assert feature_vector(text).shape == (len(FEATURE_NAMES),)
    assert values["sentences"] == 2
    assert values["constraints"] == 1


def test_normalization_drops_sensitive_metadata_and_redacts_pii():
    record = {
        "conversation_hash": "abc",
        "country": "secret",
        "hashed_ip": "private",
        "header": {"secret": 1},
        "conversation": [
            {"role": "user", "content": "Contact me at person@example.com"},
            {"role": "assistant", "content": "Sure"},
        ],
    }
    normalized = normalize_record(record, "fixture", "rev1")
    assert normalized is not None
    assert (
        "country" not in normalized and "hashed_ip" not in normalized and "header" not in normalized
    )
    assert "person@example.com" not in normalized["initial_user_message"]
    assert "REDACTED EMAIL" in normalized["initial_user_message"]
    assert redact("call +1 (415) 555-0199") != "call +1 (415) 555-0199"


def test_targets_count_only_nonempty_user_messages_and_mark_weak_targets():
    messages = [
        {"role": "user", "content": "Make a chart"},
        {"role": "assistant", "content": "Which data format should I use?"},
        {"role": "user", "content": "Actually, use CSV."},
        {"role": "assistant", "content": "Done"},
        {"role": "user", "content": ""},
    ]
    labels = label_conversation(messages)
    assert labels["user_turns"] == 2
    assert labels["followup"] is True
    assert labels["reformulation"] is True
    assert labels["label_kind"] == "weak_heuristic"


def test_followup_and_interpretive_targets_unknown_for_single_turn():
    labels = label_conversation(
        [{"role": "user", "content": "hello"}, {"role": "assistant", "content": "hi"}]
    )
    assert labels["user_turns"] == 1
    assert labels["followup"] is False
    assert labels["clarification"] is None
    assert labels["reformulation"] is None
