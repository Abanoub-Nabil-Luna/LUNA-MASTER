package com.veio.companion.data

/**
 * فواصل أيام في المحادثة: تحدد أين تُدرج "اليوم/أمس/تاريخ"
 * بحسب تغير اليوم بين رسالتين متتاليتين (يوم = 24 ساعة مرجعية
 * مُمررة — بلا تقويم فعلي هنا).
 */
class DayDividerModel {
    data class Item(val isDivider: Boolean, val label: String, val msgId: String = "")

    private val dayMs = 24L * 60 * 60 * 1000

    fun build(messages: List<ChatBubbleGrouper.Msg>, nowMs: Long): List<Item> {
        val out = mutableListOf<Item>()
        var lastDay = -1L
        for (m in messages) {
            val day = m.atMs / dayMs
            if (day != lastDay) {
                out.add(Item(true, labelFor(m.atMs, nowMs)))
                lastDay = day
            }
            out.add(Item(false, "", m.id))
        }
        return out
    }

    private fun labelFor(atMs: Long, nowMs: Long): String {
        val days = (nowMs - atMs) / dayMs
        return when {
            days <= 0 -> "اليوم"
            days == 1L -> "أمس"
            else -> "قبل " + days + " أيام"
        }
    }

    /** عدد الفواصل المتوقع. */
    fun dividerCount(messages: List<ChatBubbleGrouper.Msg>): Int =
        build(messages, Long.MAX_VALUE).count { it.isDivider }
    }
