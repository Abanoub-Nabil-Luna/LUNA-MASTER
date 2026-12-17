package com.veio.companion.data

/**
 * إعدادات قنوات الإشعارات الافتراضية: قنوات محصورة (رسائل،
 * مرفقات، حالات) بأهمية ثابتة، وقرار إظهار بحسب موافقة
 * المستخدم (بوابة الخصوصية) — لا قناة تُنشأ بلا موافقة.
 */
class NotificationChannelDefaults {
    enum class Channel(val id: String, val importance: Int) {
        MESSAGES("veio_messages", 3),
        ATTACHMENTS("veio_attachments", 2),
        STATUS("veio_status", 1)
    }

    /** هل القناة مسموحة؟ تتطلب موافقة الإشعارات (المرفقات والحالة ضمنها). */
    fun channelEnabled(channel: Channel, notificationsGranted: Boolean, userDisabled: Set<Channel> = emptySet()): Boolean =
        notificationsGranted && channel !in userDisabled

    /** وصف عربي قصير للقناة في الإعدادات. */
    fun describe(channel: Channel): String = when (channel) {
        Channel.MESSAGES -> "رسائل جديدة من الخادم المحلي"
        Channel.ATTACHMENTS -> "تقدم رفع وتنزيل المرفقات"
        Channel.STATUS -> "حالة الاتصال والخادم (هادئة)"
    }

    /** الأهمية مقيدة 1..3 (بلا أصوات مزعجة). */
    fun cappedImportance(channel: Channel): Int = channel.importance.coerceIn(1, 3)
}
