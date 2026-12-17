package com.veio.companion.data

/**
 * ملاحظات الإصدار للمستخدم: تحول سجل تغييرات تقني إلى جمل قصيرة
 * بلا مصطلحات، بحسب "ما الجديد لي" لكل إصدار. القرار مغلق بالحد.
 */
class CompanionReleaseNotesModel(
    private val maxBullets: Int = 5
) {
    init { require(maxBullets in 1..20) { "حد البنود 1..20" } }

    data class Note(val version: String, val bullets: List<String>)

    /** يبني ملاحظات من إدخالات خام (إصدار، نص تقني). */
    fun build(entries: List<Pair<String, String>>): List<Note> {
        return entries.map { (version, raw) ->
            Note(version, bullets(raw))
        }
    }

    /** يقسم النص التقني لأسطر ويلخص كل سطر لجملة قصيرة. */
    fun bullets(raw: String): List<String> {
        return raw.split('\n')
            .map { cleanBullet(it) }
            .filter { it.isNotBlank() }
            .take(maxBullets)
    }

    /** تنظيف بند: بلا شرطات، بلا مسارات تقنية طويلة، بلا أسطر. */
    fun cleanBullet(line: String): String {
        var t = line.trim().removePrefix("- ").removePrefix("* ").trim()
        t = t.replace('\t', ' ')
        // مسار تقني (يحوي /): خذ الاسم الأخير فقط.
        if (t.contains('/')) {
            t = t.substringAfterLast('/')
        }
        return t.take(70)
    }

    /** عرض نصي جاهز للشاشة. */
    fun render(notes: List<Note>): String =
        notes.joinToString("\n\n") { n ->
            n.version + "\n" + n.bullets.joinToString("\n") { "• " + it }
        }
}
