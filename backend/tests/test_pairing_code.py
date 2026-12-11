from gateway.pairing_code import (
    display_pairing_code,
    generate_pairing_code,
    hash_pairing_code,
    pairing_code_matches,
)


def test_pairing_code_is_human_friendly_and_hash_only_verifiable():
    code = generate_pairing_code()
    assert len(code) == 10
    assert display_pairing_code(code) == f"{code[:5]}-{code[5:]}"
    expected = hash_pairing_code(code)
    assert pairing_code_matches(display_pairing_code(code), expected)
    assert not pairing_code_matches("00000-00000", expected)

