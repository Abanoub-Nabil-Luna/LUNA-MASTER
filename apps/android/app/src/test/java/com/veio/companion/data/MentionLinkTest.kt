package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لمحلل الإشارات وبوابة الروابط. */
class MentionLinkTest {

    // ——— MentionParserModel ———

    @Test
    fun parsesValidMentionsWithRanges() {
        val p = MentionParserModel()
        val out = p.parse("سلام @أحمد كيفك")
        assertEquals(1, out.size)
        assertEquals("أحمد", out[0].first)
        assertEquals(5, out[0].second)
        assertEquals(9, out[0].third)
    }

    @Test
    fun tooShortNameIgnored() {
        val p = MentionParserModel()
        assertTrue(p.parse("مرحبا @ab وبس").isEmpty())
    }

    @Test
    fun duplicatesCountedOnce() {
        val p = MentionParserModel()
        assertEquals(1, p.parse("@user1 و @user1 مرة ثانية").size)
    }

    @Test
    fun capLimitsMentions() {
        val p = MentionParserModel(maxMentions = 2)
        assertEquals(2, p.parse("@aaaa @bbbb @cccc @dddd").size)
    }

    @Test
    fun suggestionsOnlyWhileTypingName() {
        val p = MentionParserModel()
        assertTrue(p.shouldShowSuggestions("مرحبا @"))
        assertFalse(p.shouldShowSuggestions("مرحبا @أحم" + '$' + "d"))
        assertFalse(p.shouldShowSuggestions("مرحبا @أحم\\$d"))
        assertFalse(p.shouldShowSuggestions("بدون إشارة"))
    }

    // ——— LinkPreviewGateModel ———

    @Test
    fun unknownHostNeverPreviews() {
        val g = LinkPreviewGateModel()
        assertEquals(
            LinkPreviewGateModel.Decision.NO_PREVIEW,
            g.decide("https://tracker.example.net/x", true)
        )
    }

    @Test
    fun allowedHostTextOnlyUntilTap() {
        val g = LinkPreviewGateModel()
        assertEquals(
            LinkPreviewGateModel.Decision.TEXT_ONLY,
            g.decide("https://example.org/page", false)
        )
        assertEquals(
            LinkPreviewGateModel.Decision.TAP_TO_LOAD,
            g.decide("https://example.org/page", true)
        )
    }

    @Test
    fun localhostAlwaysAllowed() {
        val g = LinkPreviewGateModel()
        assertEquals(
            LinkPreviewGateModel.Decision.TEXT_ONLY,
            g.decide("http://127.0.0.1:8080/feed", false)
        )
    }

    @Test
    fun trackingParamsStripped() {
        val g = LinkPreviewGateModel()
        val clean = g.stripTracking("https://example.org/a?utm_source=x&id=7&fbclid=y")
        assertEquals("https://example.org/a?id=7", clean)
        assertEquals("https://example.org/a", g.stripTracking("https://example.org/a?gclid=1"))
    }

    @Test
    fun previewTextCappedWithEllipsis() {
        val g = LinkPreviewGateModel()
        val long = "ط".repeat(200)
        val out = g.previewText(long, 80)
        assertEquals(80, out.length)
        assertTrue(out.endsWith("…"))
    }

    @Test
    fun hostExtractionCoversPortsAndPaths() {
        val g = LinkPreviewGateModel()
        assertEquals("example.org", g.hostOf("http://example.org:8080/a/b"))
        assertEquals("EXAMPLE.ORG".lowercase(), g.hostOf("EXAMPLE.ORG"))
    }
}
