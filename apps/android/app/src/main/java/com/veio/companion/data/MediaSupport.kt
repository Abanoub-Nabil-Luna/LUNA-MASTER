package com.veio.companion.data

/**
 * أدوات وسائط نقية (JDK فقط) لرفيق Android — بلا مكتبات ولا وصول ملفات:
 * - sniffMime: تمييز النوع من التواقيع السحرية للبايتات (أضمن من الامتداد
 *   الذي قد يكون مخادعًا) ويغطي قوائم الخادم البيضاء تمامًا.
 * - humanBytes / formatDurationMs: تنسيق عربي موحد للعرض.
 * التواقيع المدعومة: JPEG (FF D8 FF)، PNG، WebP (RIFF..WEBP)، PDF (%PDF)،
 * OGG (OggS)، MP4/M4A (..ftyp)، MP3 (ID3 أو مزامنة 0xFFE0).
 */
object MediaSupport {

    /** يخمّن النوع من أول بايتات الملف؛ null إن لم يتعرف عليه. */
    fun sniffMime(bytes: ByteArray): String? {
        if (bytes.size < 4) return null
        if (matches(bytes, intArrayOf(0xFF, 0xD8, 0xFF))) return "image/jpeg"
        if (matches(bytes, intArrayOf(0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A))) return "image/png"
        if (bytes[0] == 'R'.code.toByte() && bytes[1] == 'I'.code.toByte() &&
            bytes[2] == 'F'.code.toByte() && bytes[3] == 'F'.code.toByte() && bytes.size >= 12
        ) {
            val kind = String(bytes, 8, 4, Charsets.US_ASCII)
            if (kind == "WEBP") return "image/webp"
            if (kind == "WAVE") return "audio/wav"
        }
        if (matchesAscii(bytes, "%PDF")) return "application/pdf"
        if (matchesAscii(bytes, "OggS")) return "audio/ogg"
        if (bytes.size >= 8 && bytes[4] == 'f'.code.toByte() && bytes[5] == 't'.code.toByte() &&
            bytes[6] == 'y'.code.toByte() && bytes[7] == 'p'.code.toByte()
        ) {
            return "audio/mp4"
        }
        if (matchesAscii(bytes, "ID3")) return "audio/mpeg"
        if ((bytes[0].toInt() and 0xFF) == 0xFF && (bytes[1].toInt() and 0xE0) == 0xE0) return "audio/mpeg"
        return null
    }

    /** أقصى حجم خام قبل base64 لكل نوع (حدود العميل الأضيق من حدود الخادم). */
    fun maxRawBytesFor(mime: String): Long? = when (mime) {
        "image/jpeg", "image/png", "image/webp" -> 3L * 1024 * 1024
        "application/pdf" -> 7L * 1024 * 1024
        "audio/ogg", "audio/mp4", "audio/mpeg", "audio/webm" -> 3L * 1024 * 1024
        else -> null
    }

    /** تنسيق حجم قابل للقراءة بالعربية: 0 بايت، 512 بايت، 1.5 ميجابايت… */
    fun humanBytes(bytes: Long): String {
        val safe = if (bytes < 0) 0L else bytes
        if (safe < 1024) return safe.toString() + " بايت"
        val kb = safe / 1024.0
        if (kb < 1024.0) return trimOneDecimal(kb) + " كيلوبايت"
        val mb = kb / 1024.0
        if (mb < 1024.0) return trimOneDecimal(mb) + " ميجابايت"
        val gb = mb / 1024.0
        return trimOneDecimal(gb) + " جيجابايت"
    }

    /** تنسيق مدة للعرض: 0:59، 1:05، 1:02:03. */
    fun formatDurationMs(durationMs: Long): String {
        val totalSeconds = (if (durationMs < 0) 0L else durationMs) / 1000L
        val hours = totalSeconds / 3600L
        val minutes = (totalSeconds % 3600L) / 60L
        val seconds = totalSeconds % 60L
        return if (hours > 0) {
            hours.toString() + ":" + two(minutes) + ":" + two(seconds)
        } else {
            minutes.toString() + ":" + two(seconds)
        }
    }

    private fun trimOneDecimal(value: Double): String {
        val rounded = (value * 10).toLong() / 10.0
        return if (rounded == rounded.toLong().toDouble()) {
            rounded.toLong().toString()
        } else {
            rounded.toString()
        }
    }

    private fun two(value: Long): String = if (value < 10) "0" + value else value.toString()

    private fun matches(bytes: ByteArray, expected: IntArray): Boolean {
        if (bytes.size < expected.size) return false
        for (index in expected.indices) {
            if ((bytes[index].toInt() and 0xFF) != expected[index]) return false
        }
        return true
    }

    private fun matchesAscii(bytes: ByteArray, prefix: String): Boolean {
        if (bytes.size < prefix.length) return false
        for (index in prefix.indices) {
            if (bytes[index] != prefix[index].code.toByte()) return false
        }
        return true
    }
}
