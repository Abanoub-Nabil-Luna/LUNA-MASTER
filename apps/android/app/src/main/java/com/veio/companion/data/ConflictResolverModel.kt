package com.veio.companion.data

/**
 * حسم تعارض مزامنة محلي (نموذج): قاعدة آخر تعديل، حماية
 * الحذف، وكسر تعادل بطابع أو معرف. قرارات فقط بلا ملفات.
 */
class ConflictResolverModel {
    enum class Verdict { KEEP_LOCAL, KEEP_REMOTE, NEEDS_REVIEW }

    data class Side(val id: String, val ts: Long, val deleted: Boolean, val hash: String)

    /** قرار حسم بحسب القواعد بالترتيب:
     *  1) حذف متطابق → أي جهة (نفس الحالة).
     *  2) حذف أحادي → يفوز الحذف (حماية من الإحياء).
     *  3) بصمة متطابقة → أي جهة.
     *  4) آخر تعديل يفوز؛ التعادل الزمني يحتاج مراجعة.
     */
    fun resolve(local: Side, remote: Side): Verdict {
        if (local.hash == remote.hash && !local.deleted && !remote.deleted) {
            return Verdict.KEEP_LOCAL
        }
        if (local.deleted && remote.deleted) return Verdict.KEEP_LOCAL
        if (local.deleted != remote.deleted) {
            return if (local.deleted) Verdict.KEEP_LOCAL else Verdict.KEEP_REMOTE
        }
        if (local.ts > remote.ts) return Verdict.KEEP_LOCAL
        if (remote.ts > local.ts) return Verdict.KEEP_REMOTE
        return Verdict.NEEDS_REVIEW
    }

    /** شرح عربي للقرار لعرضه في السجل. */
    fun explain(v: Verdict): String = when (v) {
        Verdict.KEEP_LOCAL -> "أُبقي النسخة المحلية"
        Verdict.KEEP_REMOTE -> "أُبقي النسخة من الخادم"
        Verdict.NEEDS_REVIEW -> "تعادل زمني: يحتاج مراجعة"
    }
}
