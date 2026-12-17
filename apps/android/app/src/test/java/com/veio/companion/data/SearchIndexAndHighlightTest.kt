package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ConversationSearchIndexTest {

    @Test
    fun andQueryAcrossWords() {
        val idx = ConversationSearchIndex()
        idx.add("1", "تقرير المبيعات الربعي")
        idx.add("2", "تقرير المخزون")
        idx.add("3", "المبيعات الشهرية")
        assertEquals(listOf("1", "3"), idx.query("المبيعات").sorted())
        assertEquals(listOf("1"), idx.query("تقرير المبيعات"))
        assertEquals(emptyList<String>(), idx.query("تقرير المخزون الربعي".let { "المبيعات" }))
    }

    @Test
    fun emptyAndSingleCharQueries() {
        val idx = ConversationSearchIndex()
        idx.add("1", "كلمة")
        assertEquals(emptyList<String>(), idx.query(""))
        assertEquals(emptyList<String>(), idx.query("ك")) // كلمة قصيرة تُهمل
    }

    @Test
    fun caseInsensitive() {
        val idx = ConversationSearchIndex()
        idx.add("1", "Invoice Report")
        assertEquals(listOf("1"), idx.query("invoice"))
        assertEquals(listOf("1"), idx.query("INVOICE"))
    }

    @Test
    fun removeDropsFromIndex() {
        val idx = ConversationSearchIndex()
        idx.add("1", "تقرير")
        idx.remove("1")
        assertEquals(emptyList<String>(), idx.query("تقرير"))
        assertNull(idx.titleOf("1"))
    }

    @Test
    fun blankIgnored() {
        val idx = ConversationSearchIndex()
        idx.add("", "عنوان")
        idx.add("1", "")
        assertEquals(0, idx.size())
    }

    @Test
    fun maxResultsCap() {
        val idx = ConversationSearchIndex(maxResults = 3)
        for (i in 1..10) idx.add("i" + i, "مشترك " + i)
        assertEquals(3, idx.query("مشترك").size)
    }
}

class HighlightRulesModelTest {

    private val h = HighlightRulesModel(maxHighlights = 3)

    @Test
    fun spansFoundCapped() {
        val line = "أ ب أ ب أ ب أ"
        val spans = h.spans(line, "أ")
        assertEquals(3, spans.size) // حد أقصى 3
        assertEquals(0, spans[0].start)
    }

    @Test
    fun noTermNoSpans() {
        assertTrue(h.spans("سطر", "").isEmpty())
        assertTrue(h.spans("", "نص").isEmpty())
        assertTrue(h.spans("سطر", "غير موجود").isEmpty())
    }

    @Test
    fun contextTrims() {
        val line = "0123456789abcdef"
        val span = HighlightRulesModel.Span(4, 8)
        val out = h.contextAround(line, span, context = 2)
        assertEquals("…23456789…", out)
    }

    @Test
    fun nullSpanTakesHead() {
        assertEquals("0123", h.contextAround("0123456789", null, context = 2))
    }

    @Test
    fun displayableBounds() {
        assertTrue(h.displayable("سطر"))
        assertEquals(false, h.displayable(""))
        assertEquals(false, h.displayable("x".repeat(301)))
    }
}
