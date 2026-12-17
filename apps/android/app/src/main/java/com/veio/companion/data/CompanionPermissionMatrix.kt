package com.veio.companion.data

/**
 * مصفوفة أذونات الرفيق: لكل مستوى ثقة، مجموعة قدرات مسموحة
 * (قراءة، رفع مرفقات، حذف محلي). الافتراضي: أقل صلاحية.
 */
class CompanionPermissionMatrix {
    enum class Capability { READ_SYNC, UPLOAD_ATTACHMENT, DELETE_LOCAL, MANAGE_DEVICES }

    private val matrix: Map<DeviceTrustLevels.Level, Set<Capability>> = mapOf(
        DeviceTrustLevels.Level.NEW to setOf(Capability.READ_SYNC),
        DeviceTrustLevels.Level.REPAIRED to setOf(Capability.READ_SYNC, Capability.UPLOAD_ATTACHMENT),
        DeviceTrustLevels.Level.TRUSTED to setOf(
            Capability.READ_SYNC, Capability.UPLOAD_ATTACHMENT, Capability.DELETE_LOCAL
        ),
        DeviceTrustLevels.Level.BLOCKED to emptySet()
    )

    fun can(level: DeviceTrustLevels.Level, cap: Capability): Boolean =
        cap in (matrix[level] ?: emptySet())

    fun capabilities(level: DeviceTrustLevels.Level): Set<Capability> =
        matrix[level]?.toSet() ?: emptySet()

    /** إدارة الأجهزة مستوى موثوق فقط. */
    fun canManage(level: DeviceTrustLevels.Level): Boolean =
        can(level, Capability.MANAGE_DEVICES)

    fun matrixSummary(): Map<String, Int> =
        matrix.entries.associate { it.key.name to it.value.size }
}
