from loky_error_log import ErrorLog


def test_error_log_scrubs_common_api_key_patterns(tmp_path):
    logger = ErrorLog(tmp_path)
    path = logger.record('image-provider', 'request failed api_key=super-secret-token sk-abcdefghijklmnopqrstuv AIza12345678901234567890')
    text = path.read_text(encoding='utf-8')
    assert 'super-secret-token' not in text
    assert 'sk-abcdefghijklmnopqrstuv' not in text
    assert 'AIza12345678901234567890' not in text
    assert '[HIDDEN]' in text or '[HIDDEN_OPENAI_KEY]' in text
    assert 'request failed' in logger.tail(1)


def test_error_log_clear(tmp_path):
    logger = ErrorLog(tmp_path)
    logger.record('chat', 'sample error')
    assert logger.clear()
    assert logger.tail() == 'سجل الأخطاء فارغ.'
