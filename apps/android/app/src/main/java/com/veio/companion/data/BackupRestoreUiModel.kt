package com.veio.companion.data

/**
 * نموذج واجهة نسخ احتياطي واستعادة: خطط نسخ (ما يُشمل)،
 * التحقق من كلمة مرور للتشفير المحلي، وحالة عملية.
 * لا يلمس أي شبكة — بنية واجهة فقط.
 */
class BackupRestoreUiModel {
    enum class OpState { IDLE, RUNNING, DONE, FAILED }

    data class Plan(val id: String, val includeMessages: Boolean,
                    val includeAttachments: Boolean, val includeSettings: Boolean)

    val defaultPlans = listOf(
        Plan("light", true, false, true),
        Plan("full", true, true, true),
        Plan("messages_only", true, false, false)
    )

    var state: OpState = OpState.IDLE
        private set

    fun findPlan(id: String): Plan? = defaultPlans.firstOrNull { it.id == id }

    /** كلمة مرور تشفير محلية: 8-64 حرفًا مع رقم. */
    fun validatePassphrase(pass: String): Boolean {
        if (pass.length < 8 || pass.length > 64) return false
        return pass.any { it.isDigit() }
    }

    fun start(planId: String, pass: String): Boolean {
        if (state == OpState.RUNNING) return false
        val plan = findPlan(planId) ?: return false
        if (!validatePassphrase(pass)) return false
        state = OpState.RUNNING
        return true
    }

    fun complete(ok: Boolean) {
        state = if (ok) OpState.DONE else OpState.FAILED
    }

    fun reset() { state = OpState.IDLE }

    /** وصف عربي لما يشمله معرّف الخطة. */
    fun describe(planId: String): String? {
        val p = findPlan(planId) ?: return null
        val parts = mutableListOf<String>()
        if (p.includeMessages) parts.add("الرسائل")
        if (p.includeAttachments) parts.add("المرفقات")
        if (p.includeSettings) parts.add("الإعدادات")
        return parts.joinToString(" + ")
    }
}
