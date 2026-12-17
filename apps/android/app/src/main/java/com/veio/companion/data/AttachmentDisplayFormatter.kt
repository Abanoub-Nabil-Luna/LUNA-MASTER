package com.veio.companion.data

/**
 * تنسيق المرفقات المعروضة: سطر وصف قصير بحسب النوع والحجم،
 * وقرار إظهار زر "تنزيل" أو "معاينة" بحسب النوع والشبكة.
 */
class AttachmentDisplayFormatter {
    enum class Net { WIFI, CELLULAR, OFFLINE }
    enum class Kind { IMAGE, PDF, AUDIO, OTHER }

    fun describe(kind: Kind, sizeBytes: Long, name: String): String {
        val kindLabel = when (kind) {
            Kind.IMAGE -> "صورة"
            Kind.PDF -> "مستند"
            Kind.AUDIO -> "صوت"
            Kind.OTHER -> "ملف"
        }
        return kindLabel + " • " + humanSize(sizeBytes) + " • " + name.take(24)
    }

    fun humanSize(bytes: Long): String = when {
        bytes < 0 -> "—"
        bytes < 1024L -> bytes.toString() + " بايت"
        bytes < 1024L * 1024L -> (bytes / 1024L).toString() + " ك.ب"
        else -> (bytes / (1024L * 1024L)).toString() + " م.ب"
    }

    /** قرار الأزرار: المعاينة تتطلب شبكة؛ التنزيل متاح دائمًا إلا أوفلاين. */
    fun showPreview(kind: Kind, net: Net): Boolean = net != Net.OFFLINE && kind != Kind.OTHER

    fun showDownload(net: Net): Boolean = net != Net.OFFLINE

    /** حد معاينة على خلوي: مرفقات ثقيلة تنتظر واي فاي. */
    fun cellularPreviewLimit(): Long = 2L * 1024 * 1024

    fun canPreviewOnCellular(kind: Kind, sizeBytes: Long): Boolean =
        sizeBytes <= cellularPreviewLimit() && kind != Kind.PDF
}
