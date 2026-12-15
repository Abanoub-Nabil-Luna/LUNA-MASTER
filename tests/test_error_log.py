from loky_error_log import ErrorLog


def test_error_log_scrubs_common_api_key_patterns(tmp_path):
    logger = ErrorLog(tmp_path)
    sample = (
        'request failed api_key=super-secret-token '
        'sk-abcdefghijklmnopqrstuv AIza12345678901234567890123456789012'
    )
    path = logger.record('image-provider', sample)
    text = path.read_text(encoding='utf-8')
    assert 'super-secret-token' not in text
    assert 'sk-abcdefghijklmnopqrstuv' not in text
    assert 'AIza12345678901234567890123456789012' not in text
    assert '[HIDDEN]' in text or '[HIDDEN_OPENAI_KEY]' in text
    assert 'request failed' in logger.tail(1)


def test_error_log_clear(tmp_path):
    logger = ErrorLog(tmp_path)
    logger.record('chat', 'sample error')
    assert logger.clear()
    assert logger.tail() == 'سجل الأخطاء فارغ.'


def test_error_log_uses_canonical_scrubber_for_groq_github_and_bearer_tokens(tmp_path):
    logger = ErrorLog(tmp_path)
    secrets = (
        "gsk_abcdefghijklmnop123456 "
        "ghp_abcdefghijklmnopqrstuvwxyz123456 "
        "Bearer abcdefghijklmnopqrstuvwxyz0123456789"
    )
    path = logger.record("integration", "request failed " + secrets)
    written = path.read_text(encoding="utf-8")
    tailed = logger.tail(1)
    for secret in (
        "gsk_abcdefghijklmnop123456",
        "ghp_abcdefghijklmnopqrstuvwxyz123456",
        "abcdefghijklmnopqrstuvwxyz0123456789",
    ):
        assert secret not in written
        assert secret not in tailed
    assert "[HIDDEN]" in written


def test_error_log_tail_scrubs_legacy_entries(tmp_path):
    logger = ErrorLog(tmp_path)
    logger.path.parent.mkdir(parents=True, exist_ok=True)
    legacy_secret = "ghp_abcdefghijklmnopqrstuvwxyz123456"
    logger.path.write_text(
        "[legacy] leaked historical token " + legacy_secret + "\n",
        encoding="utf-8",
    )

    assert legacy_secret not in logger.tail(1)
    assert "[HIDDEN]" in logger.tail(1)
