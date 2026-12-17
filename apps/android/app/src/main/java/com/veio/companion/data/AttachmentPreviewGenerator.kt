package com.veio.companion.data

/**
 * مولّد معاينة المرفقات: يصف ما يجب عرضه في فقاعة المحادثة
 * (أيقونة، بُعد مصغّر، نص بديل) بلا تحميل فعلي — وصف ذري
 * للعرض، صالح للاختبار JVM.
 */
class AttachmentPreviewGenerator {
    enum class Kind { IMAGE, PDF, AUDIO, TEXT, OTHER }

    data class Preview(
        val kind: Kind,
        val widthPx: Int,
        val heightPx: Int,
        val label: String,
        val needsThumbnail: Boolean
    )

    private val imageExt = setOf("jpg", "jpeg", "png", "gif", "webp")
    private val audioExt = setOf("mp3", "m4a", "wav", "ogg")

    fun kindFor(name: String): Kind {
        val ext = name.substringAfterLast('.', "").lowercase()
        return when {
            ext in imageExt -> Kind.IMAGE
            ext == "pdf" -> Kind.PDF
            ext in audioExt -> Kind.AUDIO
            ext in setOf("txt", "md", "csv") -> Kind.TEXT
            else -> Kind.OTHER
        }
    }

    /** أبعاد المصغرة محفوظة النسبة داخل صندوق 200×200. */
    fun thumbnailDims(origW: Int, origH: Int): Pair<Int, Int> {
        require(origW > 0 && origH > 0) { "أبعاد غير صالحة" }
        val box = 200
        val scale = minOf(box.toFloat() / origW, box.toFloat() / origH)
        return Pair((origW * scale).toInt().coerceAtLeast(1), (origH * scale).toInt().coerceAtLeast(1))
    }

    fun previewFor(name: String, sizeBytes: Long): Preview {
        val kind = kindFor(name)
        val label = when (kind) {
            Kind.IMAGE -> "صورة"
            Kind.PDF -> "مستند PDF"
            Kind.AUDIO -> "صوت"
            Kind.TEXT -> "نص"
            Kind.OTHER -> "ملف"
        }
        val humanSize = formatSize(sizeBytes)
        val needsThumb = kind == Kind.IMAGE || kind == Kind.PDF
        val (w, h) = if (kind == Kind.IMAGE) thumbnailDims(400, 300) else Pair(200, 200)
        return Preview(kind, w, h, label + " — " + humanSize, needsThumb)
    }

    fun formatSize(bytes: Long): String = when {
        bytes < 1024L -> bytes.toString() + " B"
        bytes < 1024L * 1024L -> (bytes / 1024L).toString() + " KB"
        else -> String.format("%.1f MB", bytes / (1024.0 * 1024.0))
    }
}
