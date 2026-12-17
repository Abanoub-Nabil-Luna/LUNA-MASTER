package com.veio.companion.data

/**
 * مبدّل ملف تعريف الشبكة: عند تنقّل المالك بين شبكات (منزل/مكتب/
 * بيانات الجوال) يقرر هل يعيد الاتصال بالخادم ويبث الأحداث أم ينتظر.
 * كل شبكة لها ملف تعريف مضاف يدويًا — بلا اكتشاف آمن تلقائي.
 */
class NetworkProfileSwitcher {

    data class Profile(
        val name: String,
        val ssidLike: String,          // مطابقة تقريبية لاسم الشبكة (تقني)
        val serverAddress: String,
        val trustLevel: Int            // 0=غير موثوق 1=شبكة منزلية/مكتب 2=VPN موثوق
    )

    data class Decision(val reconnect: Boolean, val reason: String)

    private val profiles = LinkedHashMap<String, Profile>()
    private var activeName: String? = null

    fun add(p: Profile): Boolean {
        if (p.name.isBlank() || p.ssidLike.isBlank() || p.serverAddress.isBlank()) return false
        if (p.trustLevel !in 0..2) return false
        profiles[p.name] = p
        return true
    }

    fun remove(name: String) {
        profiles.remove(name)
        if (activeName == name) activeName = null
    }

    fun known(): List<String> = profiles.keys.toList()

    fun active(): Profile? = activeName?.let { profiles[it] }

    /** قرار عند ظهور شبكة جديدة (باسمها التقني). */
    fun onNetworkSeen(ssidLike: String, wasConnected: Boolean): Decision {
        val match = profiles.values.firstOrNull { it.ssidLike == ssidLike }
        if (match == null) {
            return Decision(false, "شبكة غير معروفة — بلا اتصال تلقائي")
        }
        if (match.trustLevel == 0) {
            return Decision(false, "شبكة موسومة غير موثوقة — الاتصال يدوي فقط")
        }
        if (activeName == match.name && wasConnected) {
            return Decision(false, "على نفس الشبكة المعروفة — لا تغيير")
        }
        activeName = match.name
        return Decision(true, "انتقلنا لـ" + match.name + " — إعادة اتصال بخادم " + match.serverAddress)
    }

    /** قرار عند فقدان الشبكة: أعد المحاولة على الشبكة الموثوقة التالية أو انتظر. */
    fun onLost(): Decision {
        val next = profiles.values.firstOrNull { it.trustLevel >= 2 && it.name != activeName }
        return if (next != null) {
            activeName = next.name
            Decision(true, "الشبكة الحالية ضاعت — جرّب " + next.name)
        } else {
            Decision(false, "لا بديل موثوق — انتظر عودة الشبكة")
        }
    }
}
