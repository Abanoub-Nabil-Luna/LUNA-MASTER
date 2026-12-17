package com.veio.companion.data

/**
 * مدقق بصمة المرفق: قبل الرفع يفحص أن البصمة المحسوبة تظهر مرتين
 * متتاليتين مختلفتين (منع خطأ القراءة العابر) — بلا قرص هنا: المدخل
 * بصمات محسوبة من طبقة القراءة. SHA-256 قصير العرض (12 خانة).
 */
class AttachmentChecksumVerifier {

    data class Result(val stable: Boolean, val display: String, val reason: String)

    /** بصمة عرض قصيرة من هكس كامل. */
    fun shortDisplay(sha256Hex: String): String {
        val clean = sha256Hex.trim().lowercase()
        if (clean.length != 64 || clean.any { it !in '0'..'9' && it !in 'a'..'f' }) {
            return "بصمة غير صالحة"
        }
        return clean.take(12)
    }

    /** قرار الثبات: بصمتان من قراءتين مختلفتين يجب أن تتطابقا. */
    fun verify(firstHex: String, secondHex: String): Result {
        val a = firstHex.trim().lowercase()
        val b = secondHex.trim().lowercase()
        if (!isValid(a)) return Result(false, shortDisplay(a), "القراءة الأولى أعطت بصمة غير صالحة")
        if (!isValid(b)) return Result(false, shortDisplay(b), "القراءة الثانية أعطت بصمة غير صالحة")
        return if (a == b) {
            Result(true, shortDisplay(a), "الثبات مؤكد: " + shortDisplay(a))
        } else {
            Result(false, shortDisplay(a), "البصمتان تختلفتان بين القراءتين — الملف متغير، أعد المحاولة")
        }
    }

    /** مقارنة بصمة محلية مع بصمة أعلنها الخادم بعد الرفع. */
    fun matchesServer(localHex: String, serverHex: String): Boolean {
        val a = localHex.trim().lowercase()
        val b = serverHex.trim().lowercase()
        return isValid(a) && isValid(b) && a == b
    }

    private fun isValid(hex: String): Boolean =
        hex.length == 64 && hex.all { it in '0'..'9' || it in 'a'..'f' }
}
