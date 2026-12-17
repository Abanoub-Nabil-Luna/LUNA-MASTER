package com.veio.companion.data

/**
 * استيراد/تصدير بيانات الرفيق: تصدير سطور نصية بترميز بسيط،
 * واستيراد بتحقق سطر بسطر (السطور التالفة تُهمل بعدّها).
 */
class CompanionTransferCodec {
    fun export(lines: List<String>): String {
        if (lines.size > 10_000) throw IllegalArgumentException("تصدير يتجاوز الحد")
        return lines.joinToString("\n") { encodeLine(it) }
    }

    /** ترميز سطر: استبدال الفاصل والسطر الجديد ببدائل آمنة. */
    fun encodeLine(s: String): String =
        s.replace("\\", "\\\\").replace("\n", "\\n").replace("|", "\\|")

    fun decodeLine(s: String): String =
        s.replace("\\|", "|").replace("\\n", "\n").replace("\\\\", "\\")

    data class ImportResult(val lines: List<String>, val skipped: Int)

    fun import(text: String): ImportResult {
        if (text.isBlank()) return ImportResult(emptyList(), 0)
        val ok = mutableListOf<String>()
        var skipped = 0
        for (raw in text.split("\n")) {
            if (raw.isBlank()) { skipped++; continue }
            ok.add(decodeLine(raw))
        }
        return ImportResult(ok, skipped)
    }
}
