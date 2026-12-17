"""luna_http_status — مرجع رموز حالة HTTP بالعربية.

رسائل معيارية، فئات، وقرارات إعادة المحاولة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

STATUS_TEXT = {
    100: "Continue", 101: "Switching Protocols", 102: "Processing",
    200: "OK", 201: "Created", 202: "Accepted", 204: "No Content",
    206: "Partial Content",
    301: "Moved Permanently", 302: "Found", 303: "See Other",
    304: "Not Modified", 307: "Temporary Redirect", 308: "Permanent Redirect",
    400: "Bad Request", 401: "Unauthorized", 402: "Payment Required",
    403: "Forbidden", 404: "Not Found", 405: "Method Not Allowed",
    406: "Not Acceptable", 408: "Request Timeout", 409: "Conflict",
    410: "Gone", 411: "Length Required", 412: "Precondition Failed",
    413: "Payload Too Large", 414: "URI Too Long", 415: "Unsupported Media Type",
    418: "I'm a teapot", 422: "Unprocessable Entity", 423: "Locked",
    428: "Precondition Required", 429: "Too Many Requests",
    431: "Request Header Fields Too Large", 451: "Unavailable For Legal Reasons",
    500: "Internal Server Error", 501: "Not Implemented", 502: "Bad Gateway",
    503: "Service Unavailable", 504: "Gateway Timeout",
    507: "Insufficient Storage", 511: "Network Authentication Required",
}

ARABIC_TEXT = {
    200: "نجاح", 201: "أُنشئ بنجاح", 202: "مقبول للمعالجة", 204: "بلا محتوى",
    206: "محتوى جزئي",
    301: "نقل نهائي", 302: "نقل مؤقت", 304: "غير معدل",
    400: "طلب تالف", 401: "غير مصادق", 403: "ممنوع", 404: "غير موجود",
    405: "طريقة غير مسموحة", 409: "تعارض", 410: "زال", 413: "حمولة كبيرة",
    415: "نوع وسائط غير مدعوم", 422: "كيان غير قابل للمعالجة",
    429: "طلبات كثيرة", 500: "خطأ داخلي", 501: "غير منفذ",
    502: "بوابة تالفة", 503: "خدمة غير متاحة", 504: "انتهاء مهلة البوابة",
}


def text(code):
    "الرسالة المعيارية أو فارغ."
    return STATUS_TEXT.get(int(code), "")


def arabic(code):
    "وصف عربي مختصر."
    return ARABIC_TEXT.get(int(code), "")


def category(code):
    "فئة الرمز: informational/success/redirect/client_error/server_error."
    code = int(code)
    if 100 <= code < 200:
        return "informational"
    if 200 <= code < 300:
        return "success"
    if 300 <= code < 400:
        return "redirect"
    if 400 <= code < 500:
        return "client_error"
    if 500 <= code < 600:
        return "server_error"
    raise ValueError("unknown status class: " + str(code))


def is_success(code):
    "2xx."
    return 200 <= int(code) < 300


def is_client_error(code):
    "4xx."
    return 400 <= int(code) < 500


def is_server_error(code):
    "5xx."
    return 500 <= int(code) < 600


def is_redirect(code):
    "3xx."
    return 300 <= int(code) < 400


def should_retry(code):
    "هل يُعاد المحاولة منطقيًا؟"
    code = int(code)
    if code in (408, 425, 429):
        return True
    return 500 <= code <= 599 and code != 501


def backoff_hint(code):
    "تلميح انتظار بالثواني حسب الرمز."
    code = int(code)
    if code == 429:
        return 60
    if code == 503:
        return 30
    if should_retry(code):
        return 5
    return 0


def from_reason(reason):
    "يرجع الرمز من نص الرسالة أو None."
    reason = str(reason or "").strip().lower()
    for code, text_value in STATUS_TEXT.items():
        if text_value.lower() == reason:
            return code
    return None


def describe(code):
    "وصف مركب: 404 Not Found — غير موجود."
    code = int(code)
    base = text(code) or "غير معروف"
    ar = arabic(code) or category(code)
    return str(code) + " " + base + " — " + ar


def codes_in_category(category_name):
    "كل رموز فئة."
    valid = ("informational", "success", "redirect", "client_error", "server_error")
    if category_name not in valid:
        raise ValueError("unknown category: " + str(category_name))
    return sorted(c for c in STATUS_TEXT if category(c) == category_name)


__all__ = [
    "STATUS_TEXT", "ARABIC_TEXT", "text", "arabic", "category",
    "is_success", "is_client_error", "is_server_error", "is_redirect",
    "should_retry", "backoff_hint", "from_reason", "describe",
    "codes_in_category",
]
