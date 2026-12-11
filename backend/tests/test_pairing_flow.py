from gateway import main
from gateway.pairing_code import hash_pairing_code


def test_mobile_code_is_required_and_rate_limited_without_storing_plaintext():
    main.agent_pairing_code_hashes.clear()
    main.pairing_code_failures.clear()
    main.agent_pairing_code_hashes[123] = hash_pairing_code("7K3M9Q4R2T")

    assert main._pairing_code_allowed("10.0.0.5", hash_pairing_code("7K3M9Q4R2T"))
    assert not main._pairing_code_allowed("10.0.0.5", "00000-00000")
    assert "7K3M9Q4R2T" not in str(main.pairing_code_failures)
    for _ in range(main.MAX_PAIRING_CODE_FAILURES):
        main._pairing_code_allowed("10.0.0.6", "00000-00000")
    assert not main._pairing_code_allowed("10.0.0.6", hash_pairing_code("7K3M9Q4R2T"))
    main.agent_pairing_code_hashes.clear()
    main.pairing_code_failures.clear()

