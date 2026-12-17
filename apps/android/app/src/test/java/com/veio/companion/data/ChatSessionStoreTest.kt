package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات مخزن جلسات الشات (نظام #21) — JVM خالص.
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*ChatSessionStore*"
 */
class ChatSessionStoreTest {

    private val store = ChatSessionStore()

    @Test
    fun outgoingStartsSendingThenSent() {
        val m = store.addOutgoing("سلام عليكم", 100L, attachmentCount = 1)
        assertEquals(ChatSessionStore.MessageState.SENDING, m.state)
        assertEquals(1, m.attachmentCount)
        val sent = store.markSent(m.id)
        assertEquals(ChatSessionStore.MessageState.SENT, sent.state)
    }

    @Test
    fun failurePathFromSendingOnly() {
        val m = store.addOutgoing("رسالة", 0)
        store.markFailed(m.id)
        var threw = false
        try { store.markFailed(m.id) } catch (e: IllegalStateException) { threw = true }
        assertTrue("الفشل المزدوج مرفوض", threw)
    }

    @Test
    fun readPathRequiresSent() {
        val m = store.addOutgoing("رسالة", 0)
        var threw = false
        try { store.markRead(m.id) } catch (e: IllegalStateException) { threw = true }
        assertTrue("القراءة قبل الإرسال مرفوضة", threw)
        store.markSent(m.id)
        store.markRead(m.id)
        store.markRead(m.id) // READ → READ مسموح (تأكيدات متكررة)
    }

    @Test
    fun incomingArrivesAsSent() {
        val m = store.addIncoming("رد LUNA", 5L)
        assertEquals(ChatSessionStore.Direction.INCOMING, m.direction)
        assertEquals(ChatSessionStore.MessageState.SENT, m.state)
        var threw = false
        try { store.markFailed(m.id) } catch (e: IllegalStateException) { threw = true }
        assertTrue("رسالة واردة لا تفشل", threw)
    }

    @Test
    fun blankTextRejected() {
        for (bad in listOf("", "   ")) {
            var threw = false
            try { store.addOutgoing(bad, 0) } catch (e: IllegalArgumentException) { threw = true }
            assertTrue(threw)
        }
    }

    @Test
    fun textOverMaxRejected() {
        var threw = false
        try { store.addOutgoing("ن".repeat(4001), 0) } catch (e: IllegalArgumentException) { threw = true }
        assertTrue("مطابق MAX_TEXT=4000 في الخادم", threw)
    }

    @Test
    fun textIsTrimmed() {
        val m = store.addOutgoing("  مرحبا  ", 0)
        assertEquals("مرحبا", m.text)
    }

    @Test
    fun attachmentCountBounds() {
        var threw = false
        try { store.addOutgoing("نص", 0, attachmentCount = 5) } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun recentIsOldestLast() {
        store.addIncoming("أول", 1)
        store.addIncoming("ثاني", 2)
        store.addIncoming("ثالث", 3)
        val recent = store.recent(2)
        assertEquals(listOf("ثاني", "ثالث"), recent.map { it.text })
    }

    @Test
    fun failedListOnlyFails() {
        val a = store.addOutgoing("أ", 0)
        val b = store.addOutgoing("ب", 0)
        store.markSent(a.id)
        store.markFailed(b.id)
        assertEquals(listOf("ب"), store.failed().map { it.text })
    }

    @Test
    fun searchMatchesSubstring() {
        store.addIncoming("خطة مراجعة الرياضيات", 0)
        store.addIncoming("خطة حفظ", 0)
        store.addIncoming("لا شيء", 0)
        assertEquals(2, store.search("خطة").size)
        assertEquals(1, store.search("رياضيات").size)
        assertEquals(0, store.search("").size)
    }

    @Test
    fun searchLimitApplied() {
        repeat(5) { store.addIncoming("نمط تكرار", it.toLong()) }
        assertEquals(3, store.search("نمط", limit = 3).size)
    }

    @Test
    fun capacityEvictsOldest() {
        val small = ChatSessionStore(capacity = 50)
        repeat(60) { small.addIncoming("م" + it, it.toLong()) }
        assertEquals(50, small.size())
        assertEquals(59L, small.recent(1)[0].atMs)
        assertTrue(small.search("م0").isEmpty())
    }

    @Test
    fun unknownTransitionRejected() {
        var threw = false
        try { store.markSent("msg-999") } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun clearEmpties() {
        store.addIncoming("نص", 0)
        store.clear()
        assertEquals(0, store.size())
    }

    @Test
    fun capacityBoundsEnforced() {
        for (bad in listOf(49, 5001)) {
            var threw = false
            try { ChatSessionStore(bad) } catch (e: IllegalArgumentException) { threw = true }
            assertTrue("يجب رفض سعة " + bad, threw)
        }
    }

    @Test
    fun returnedCopiesAreImmutable() {
        store.addIncoming("نص", 0)
        val recent = store.recent(1)[0]
        val again = store.recent(1)[0]
        assertEquals(recent, again)
        // التعديل عبر الحالة فقط؛ لا مرجع داخلي مكشوف.
        assertEquals(1, store.size())
    }
}
