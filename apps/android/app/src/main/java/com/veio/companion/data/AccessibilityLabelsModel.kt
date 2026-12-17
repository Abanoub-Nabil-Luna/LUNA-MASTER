package com.veio.companion.data

/**
 * أوصاف إمكانية الوصول: نصوص قارئ شاشة عربية للعناصر الشائعة
 * (فقاعة، مرفق، زر إرسال، حالة)، محصورة الطول، ولا نص فارغ.
 */
class AccessibilityLabelsModel {
    fun bubble(sender: String, mine: Boolean, hasAttachment: Boolean, time: String): String {
        if (sender.isBlank()) return "رسالة"
        val who = if (mine) "أنت" else sender
        val att = if (hasAttachment) " مع مرفق" else ""
        val s = "رسالة من " + who + att + " في " + time
        return s.take(120)
    }

    fun attachment(name: String, kind: String, size: String): String {
        if (name.isBlank()) return "مرفق"
        return "مرفق " + kind + " " + name.take(30) + "، الحجم " + size
    }

    fun sendButton(enabled: Boolean): String =
        if (enabled) "إرسال الرسالة" else "إرسال الرسالة، غير متاح الآن"

    fun connection(state: String): String = "حالة الاتصال: " + state

    fun unreadBadge(count: Int): String {
        require(count >= 0) { "عدد سالب" }
        return when {
            count == 0 -> "لا رسائل غير مقروءة"
            count == 1 -> "رسالة غير مقروءة واحدة"
            count == 2 -> "رسالتان غير مقروءتان"
            count <= 10 -> count.toString() + " رسائل غير مقروءة"
            else -> "أكثر من 10 رسائل غير مقروءة"
        }
    }
}
