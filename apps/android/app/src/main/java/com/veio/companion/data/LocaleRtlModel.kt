package com.veio.companion.data

/**
 * اتجاه التخطيط حسب اللغة: عربي/عبري/فارسي → من اليمين لليسار،
 * البقية من اليسار لليمين. مغلق وقابل للاختبار.
 */
class LocaleRtlModel {
    private val rtlLanguages = setOf("ar", "he", "fa", "ur", "ps", "sd", "ckb")

    /** هل اللغة من اليمين لليسار؟ */
    fun isRtl(languageTag: String): Boolean {
        val base = languageTag.trim().lowercase().substringBefore('-').substringBefore('_')
        return rtlLanguages.contains(base)
    }

    /** محاذاة النص: بداية السطر بالنسبة لاتجاهه. */
    fun textAlign(languageTag: String): String =
        if (isRtl(languageTag)) "يمين" else "يسار"

    /** اتجاه السهم «رجوع» في الشريط العلوي. */
    fun backArrowDirection(languageTag: String): String =
        if (isRtl(languageTag)) "سهم لليمين" else "سهم لليسار"

    /** ترتيب أزرار الحوار: تأكيد/إلغاء حسب اتجاه اللغة. */
    fun dialogOrder(languageTag: String): String =
        if (isRtl(languageTag)) "إلغاء يمينًا والتأكيد يسارًا" else "إلغاء يسارًا والتأكيد يمينًا"

    /** مزج أرقام لاتينية داخل نص عربي: تبقى بترتيبها الصحيح. */
    fun mixedNumberOrder(arabicText: String, latinNumber: String): String =
        arabicText + " " + latinNumber
}
