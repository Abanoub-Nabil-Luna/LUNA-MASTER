package com.veio.companion.data

/**
 * تفويض صلاحية مؤقت بين أجهزة المستخدم: جهاز يفوض آخر
 * بقدرة محصورة ومدة، مع سلسلة تفويض مرفوضة (لا تفويض عن
 * تفويض)، وإبطال فوري.
 */
class DelegationModel {
    data class Grant(val id: String, val fromDevice: String, val toDevice: String, val capability: String, val untilMs: Long, var revoked: Boolean = false)

    private val grants = LinkedHashMap<String, Grant>()

    fun grant(id: String, from: String, to: String, capability: String, nowMs: Long, durationMs: Long): Boolean {
        if (id.isBlank() || from.isBlank() || to.isBlank() || capability.isBlank()) return false
        if (from == to) return false
        if (durationMs !in 60_000..86_400_000) return false
        // لا تفويض لجهاز مفوَّض عليه أصلًا (منع السلسلة)
        if (grants.values.any { !it.revoked && it.toDevice == from && it.untilMs > nowMs }) return false
        grants[id] = Grant(id, from, to, capability, nowMs + durationMs)
        return true
    }

    fun can(to: String, capability: String, nowMs: Long): Boolean =
        grants.values.any { !it.revoked && it.toDevice == to && it.capability == capability && nowMs < it.untilMs }

    fun revoke(id: String): Boolean {
        val g = grants[id] ?: return false
        g.revoked = true
        return true
    }

    fun activeCount(nowMs: Long): Int = grants.values.count { !it.revoked && nowMs < it.untilMs }

    fun grantsFor(device: String): List<Grant> = grants.values.filter { it.toDevice == device }
}
