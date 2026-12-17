package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test

/**
 * اختبارات JVM نقية لمحلل حزمة الإشعارات (نظام #21).
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*NotificationFeedTest*"
 */
class NotificationFeedTest {

    @Test
    fun parse_fullPayload() {
        val feed = NotificationFeedParser.parse(
            """{"items": [{"id": "n1", "title": "تذكير", "body": "جلسة مراجعة الآن",
                "created_at": "2025-01-01T10:00:00Z", "read": false}]}"""
        )
        assertEquals(1, feed.items.size)
        val item = feed.items[0]
        assertEquals("n1", item.id)
        assertEquals("تذكير", item.title)
        assertEquals("جلسة مراجعة الآن", item.body)
        assertEquals("2025-01-01T10:00:00Z", item.createdAt)
        assertEquals(false, item.read)
    }

    @Test
    fun parse_multipleItemsOrderPreserved() {
        val feed = NotificationFeedParser.parse(
            """{"items": [{"id": "a"}, {"id": "b"}, {"id": "c"}]}"""
        )
        assertEquals(listOf("a", "b", "c"), feed.items.map { it.id })
    }

    @Test
    fun parse_missingFieldsFallBackSafely() {
        val feed = NotificationFeedParser.parse("""{"items": [{}]}""")
        val item = feed.items[0]
        assertEquals("", item.id)
        assertEquals("", item.title)
        assertEquals("", item.body)
        assertEquals("", item.createdAt)
        assertEquals(false, item.read)
    }

    @Test
    fun parse_readTrueAndWrongTypesTolerated() {
        val feed = NotificationFeedParser.parse(
            """{"items": [{"id": "x", "read": true}, {"id": "y", "read": "yes"}]}"""
        )
        assertEquals(true, feed.items[0].read)
        assertEquals(false, feed.items[1].read)
    }

    @Test
    fun parse_nonObjectEntriesSkipped() {
        val feed = NotificationFeedParser.parse(
            """{"items": ["junk", 7, null, {"id": "real"}]}"""
        )
        assertEquals(listOf("real"), feed.items.map { it.id })
    }

    @Test
    fun parse_capsAtMaxItems() {
        val builder = StringBuilder("""{"items": [""")
        for (index in 0 until 150) {
            if (index > 0) builder.append(",")
            builder.append("""{"id": "n""")
            builder.append(index)
            builder.append(""""}""")
        }
        builder.append("]}")
        val feed = NotificationFeedParser.parse(builder.toString())
        assertEquals(NotificationFeedParser.MAX_ITEMS, feed.items.size)
        assertEquals("n0", feed.items.first().id)
        assertEquals("n99", feed.items.last().id)
    }

    @Test
    fun parse_emptyItems() {
        val feed = NotificationFeedParser.parse("""{"items": []}""")
        assertEquals(0, feed.items.size)
    }

    @Test
    fun parse_missingItemsKeyYieldsEmpty() {
        val feed = NotificationFeedParser.parse("""{"other": 1}""")
        assertEquals(0, feed.items.size)
    }

    @Test
    fun parse_rejectsNonObjectRoot() {
        try {
            NotificationFeedParser.parse("[]")
            fail("يجب رفض الرد غير الكائني")
        } catch (expected: JsonParseException) {
            assertTrue(expected.message!!.isNotBlank())
        }
    }

    @Test
    fun parse_rejectsCorruptJson() {
        try {
            NotificationFeedParser.parse("""{"items": [{"id": }]}""")
            fail("يجب رفض JSON التالف")
        } catch (expected: JsonParseException) {
            assertTrue(expected.message!!.isNotBlank())
        }
    }

    @Test
    fun parse_arabicContentRoundTrip() {
        val feed = NotificationFeedParser.parse(
            """{"items": [{"id": "١٢٣", "title": "مراجعة الفقه", "body": "بعد ١٥ دقيقة"}]}"""
        )
        assertEquals("مراجعة الفقه", feed.items[0].title)
        assertEquals("بعد ١٥ دقيقة", feed.items[0].body)
    }
}
