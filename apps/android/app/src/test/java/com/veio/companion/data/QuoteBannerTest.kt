package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لاقتباس الرد وشريحة الخادم. */
class QuoteBannerTest {

    // ——— ReplyQuoteModel ———

    @Test
    fun quoteFlattensAndCaps() {
        val q = ReplyQuoteModel(snippetCap = 20)
        val quote = q.build("m1", "نص  بأسطر\nوطويل   جدًا بحيث يتجاوز الحد المسموح", 10, 4)
        assertEquals(20, quote.snippet.length)
        assertTrue(quote.snippet.endsWith("…"))
        assertEquals(5, quote.offsetFromEnd) // listSize-1-index
    }

    @Test
    fun jumpWindowRules() {
        val q = ReplyQuoteModel(jumpWindow = 50)
        val near = q.build("m1", "قصير", 10, 9)
        val far = q.build("m2", "قصير", 300, 0)
        assertTrue(q.canJump(near))
        assertFalse(q.canJump(far))
    }

    @Test
    fun barTextIncludesAuthor() {
        val q = ReplyQuoteModel()
        val quote = q.build("m1", "النص", 5, 2)
        val t = q.barText(quote, " أحمد ")
        assertTrue(t.startsWith("ردًا على أحمد: "))
        assertEquals("", q.cancel())
    }

    @Test(expected = IllegalArgumentException::class)
    fun indexOutOfBoundsRejected() {
        ReplyQuoteModel().build("m", "نص", 5, 9)
    }

    // ——— ServerStatusBannerModel ———

    @Test
    fun offlineStreakGrowsRetry() {
        val b = ServerStatusBannerModel(retryBaseMillis = 2000)
        b.update(ServerStatusBannerModel.Status.OFFLINE)
        val r1 = b.retryAfterMillis()
        b.update(ServerStatusBannerModel.Status.OFFLINE)
        val r2 = b.retryAfterMillis()
        assertEquals(4000L, r1)
        assertEquals(8000L, r2)
        assertTrue(b.visible())
    }

    @Test
    fun retryCapsAt30Seconds() {
        val b = ServerStatusBannerModel(retryBaseMillis = 2000)
        repeat(10) { b.update(ServerStatusBannerModel.Status.OFFLINE) }
        assertEquals(30_000L, b.retryAfterMillis())
    }

    @Test
    fun connectedResetsAndHides() {
        val b = ServerStatusBannerModel()
        repeat(3) { b.update(ServerStatusBannerModel.Status.OFFLINE) }
        b.update(ServerStatusBannerModel.Status.CONNECTED)
        assertFalse(b.visible())
        assertEquals("إيجابي", b.tone())
        assertEquals(2000L, b.retryAfterMillis())
        b.update(ServerStatusBannerModel.Status.OFFLINE)
        assertEquals(4000L, b.retryAfterMillis())
    }

    @Test
    fun connectingToneNeutral() {
        val b = ServerStatusBannerModel()
        b.update(ServerStatusBannerModel.Status.CONNECTING)
        assertEquals("محايد", b.tone())
        assertTrue(b.text().contains("يتصل"))
    }
}
