package com.veio.companion.data

/**
 * اقتباس الرد: معاينة مختصرة للرسالة المرَدّ عليها مع قفزة
 * صالحة فقط للرسائل القريبة (نافذة رسائل محصورة). مغلق.
 */
class ReplyQuoteModel(
    private val snippetCap: Int = 80,
    private val jumpWindow: Int = 200
) {
    data class Quote(val messageId: String, val snippet: String, val offsetFromEnd: Int)

    init {
        require(snippetCap > 0 && jumpWindow > 0) { "حدود موجبة" }
    }

    /** بناء الاقتباس: قصاصة مسطحة ومكبوتة. */
    fun build(messageId: String, text: String, listSize: Int, messageIndex: Int): Quote {
        require(messageId.isNotBlank()) { "معرف الرسالة مطلوب" }
        require(listSize > 0 && messageIndex in 0 until listSize) { "فهرس خارج القائمة" }
        val flat = text.replace("\n", " ").replace("\r", " ").replace("\t", " ")
            .replace(Regex(" +"), " ").trim()
        val s = if (flat.length > snippetCap) flat.take(snippetCap - 1) + "…" else flat
        return Quote(messageId, s, listSize - 1 - messageIndex)
    }

    /** هل زر «انتقال إلى الرسالة» مفعل؟ (ضمن النافذة) */
    fun canJump(quote: Quote): Boolean = quote.offsetFromEnd <= jumpWindow

    /** نص المعاينة فوق حقل الإدخال. */
    fun barText(quote: Quote, author: String): String {
        val a = author.trim().ifEmpty { "مجهول" }
        return "ردًا على " + a + ": " + quote.snippet
    }

    /** إلغاء الرد: نص فارغ. */
    fun cancel(): String = ""
}
