package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * اختبارات إعدادات الرفيق وسجل الأحداث (نظام #21) — JVM خالص.
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*CompanionSettingsModel*" --tests "*DeviceEventsJournal*"
 */
class CompanionSettingsModelTest {

    @Test
    fun defaultsAreAllOff() {
        val s = CompanionSettingsModel.defaults()
        assertFalse(s.notificationsEnabled)
        assertFalse(s.quietHoursEnabled)
        assertFalse(s.autoUploadAttachments)
        assertFalse(s.voiceAutoSend)
        assertEquals(200, s.dataLimitMb)
    }

    @Test
    fun enablingRequiresExplicitAcknowledgement() {
        var threw = false
        try { CompanionSettingsModel.defaults().withNotificationsEnabled(true) }
        catch (e: IllegalStateException) { threw = true }
        assertTrue("بدون موافقة موثقة يجب الرفض", threw)
        val enabled = CompanionSettingsModel.defaults().withNotificationsEnabled(true, acknowledged = true)
        assertTrue(enabled.notificationsEnabled)
    }

    @Test
    fun disablingNeverRequiresAcknowledgement() {
        val s = CompanionSettingsModel.defaults().withNotificationsEnabled(true, acknowledged = true)
        val off = s.withNotificationsEnabled(false)
        assertFalse(off.notificationsEnabled)
    }

    @Test
    fun quietHoursBlockInsideWindow() {
        val s = CompanionSettingsModel.defaults()
            .withNotificationsEnabled(true, acknowledged = true)
            .withQuietHours(true, startHour = 23, endHour = 7)
        assertFalse(s.notificationsAllowedAt(23))
        assertFalse(s.notificationsAllowedAt(2))
        assertFalse(s.notificationsAllowedAt(6))
        assertTrue(s.notificationsAllowedAt(7))
        assertTrue(s.notificationsAllowedAt(12))
    }

    @Test
    fun quietHoursNonWrappingWindow() {
        val s = CompanionSettingsModel.defaults()
            .withNotificationsEnabled(true, acknowledged = true)
            .withQuietHours(true, startHour = 9, endHour = 12)
        assertFalse(s.notificationsAllowedAt(9))
        assertFalse(s.notificationsAllowedAt(11))
        assertTrue(s.notificationsAllowedAt(12))
        assertTrue(s.notificationsAllowedAt(8))
    }

    @Test
    fun disabledNotificationsBlockEverything() {
        val s = CompanionSettingsModel.defaults().withQuietHours(false, 0, 0)
        assertFalse(s.notificationsAllowedAt(12))
    }

    @Test
    fun quietHoursIgnoredWhenDisabled() {
        val s = CompanionSettingsModel.defaults()
            .withNotificationsEnabled(true, acknowledged = true)
            .withQuietHours(false, startHour = 23, endHour = 7)
        assertTrue(s.notificationsAllowedAt(23))
    }

    @Test
    fun invalidHoursRejected() {
        for (pair in listOf(-1 to 7, 24 to 7, 7 to 24)) {
            var threw = false
            try { CompanionSettingsModel.defaults().withQuietHours(true, pair.first, pair.second) }
            catch (e: IllegalArgumentException) { threw = true }
            assertTrue("يجب رفض الساعة " + pair.first + "/" + pair.second, threw)
        }
    }

    @Test
    fun dataLimitBoundsEnforced() {
        var threw = false
        try { CompanionSettingsModel.defaults().withDataLimit(5) } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
        assertEquals(500, CompanionSettingsModel.defaults().withDataLimit(500).dataLimitMb)
    }

    @Test
    fun mapRoundTripPreservesValues() {
        val s = CompanionSettingsModel.defaults()
            .withNotificationsEnabled(true, acknowledged = true)
            .withQuietHours(true, 22, 6)
            .withDataLimit(500)
            .withLowDataMode(true)
            .withAutoUploadAttachments(true)
        val restored = CompanionSettingsModel.fromMap(s.toMap())
        assertEquals(s, restored)
    }

    @Test
    fun fromMapToleratesGarbage() {
        val restored = CompanionSettingsModel.fromMap(
            mapOf(
                "notificationsEnabled" to "not-a-bool",
                "dataLimitMb" to 99_999,
                "quietStartHour" to 99,
                "unknown" to 1
            )
        )
        // كل فاسد → افتراضي.
        assertEquals(CompanionSettingsModel.defaults(), restored)
    }

    @Test
    fun fromMapAcceptsNumberForInt() {
        val restored = CompanionSettingsModel.fromMap(mapOf("dataLimitMb" to 500L))
        assertEquals(500, restored.dataLimitMb)
    }
}

class DeviceEventsJournalTest {

    private fun journal(capacity: Int = 50): DeviceEventsJournal = DeviceEventsJournal(capacity = capacity)

    @Test
    fun appendAndReadNewestFirst() {
        val j = journal()
        j.append(DeviceEventsJournal.Types.PAIRED, 100L, "code accepted")
        j.append(DeviceEventsJournal.Types.UPLOAD_OK, 200L, "voice note")
        val recent = j.recent()
        assertEquals("upload_ok", recent[0].type)
        assertEquals("paired", recent[1].type)
    }

    @Test
    fun unknownTypeRejected() {
        var threw = false
        try { journal().append("hacky_event", 0L) } catch (e: IllegalArgumentException) { threw = true }
        assertTrue(threw)
    }

    @Test
    fun capacityRotatesOldestOut() {
        val j = journal(capacity = 10)
        repeat(15) { j.append(DeviceEventsJournal.Types.SYNC_SKIPPED, it.toLong()) }
        assertEquals(10, j.size())
        // الأحدث موجود والأقدم طُرد.
        assertEquals(14L, j.recent(1)[0].atMs)
        assertFalse(j.recent(10).any { it.atMs == 0L })
    }

    @Test
    fun longDetailIsTruncated() {
        val j = journal()
        j.append(DeviceEventsJournal.Types.UPLOAD_FAILED, 0L, "x".repeat(300))
        val detail = j.recent(1)[0].detail
        assertTrue(detail.length <= 81 + 1) // 80 + علامة القص
        assertTrue(detail.endsWith("…"))
    }

    @Test
    fun hexSequencesAreRedacted() {
        val j = journal()
        j.append(DeviceEventsJournal.Types.SIGNING_REJECTED, 0L, "bad sig deadbeefdeadbeefdeadbeef in header")
        val detail = j.recent(1)[0].detail
        assertFalse(detail.contains("deadbeef"))
        assertTrue(detail.contains("[أُزيل]"))
    }

    @Test
    fun longBase64IsRedacted() {
        val j = journal()
        val b64 = "QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVphYmNkZWY=" // 44 حرفًا
        j.append(DeviceEventsJournal.Types.UPLOAD_ATTEMPT, 0L, "payload " + b64)
        val detail = j.recent(1)[0].detail
        assertFalse(detail.contains(b64))
    }

    @Test
    fun pairingCodesAreRedacted() {
        val j = journal()
        j.append(DeviceEventsJournal.Types.PAIRED, 0L, "device used ABCDEFG")
        val detail = j.recent(1)[0].detail
        assertFalse(detail.contains("ABCDEFG"))
        assertTrue(detail.contains("[رمز]"))
    }

    @Test
    fun normalShortTextSurvives() {
        val j = journal()
        j.append(DeviceEventsJournal.Types.UPLOAD_FAILED, 0L, "network timeout")
        assertEquals("network timeout", j.recent(1)[0].detail)
    }

    @Test
    fun countByTypeAggregates() {
        val j = journal()
        repeat(3) { j.append(DeviceEventsJournal.Types.UPLOAD_OK, it.toLong()) }
        j.append(DeviceEventsJournal.Types.UPLOAD_FAILED, 9L)
        val counts = j.countByType()
        assertEquals(3, counts["upload_ok"])
        assertEquals(1, counts["upload_failed"])
    }

    @Test
    fun whitespaceNormalized() {
        val j = journal()
        j.append(DeviceEventsJournal.Types.PAIRED, 0L, "a\n\n   b")
        assertEquals("a b", j.recent(1)[0].detail)
    }

    @Test
    fun clearEmptiesJournal() {
        val j = journal()
        j.append(DeviceEventsJournal.Types.PAIRED, 0L)
        j.clear()
        assertEquals(0, j.size())
    }

    @Test
    fun recentLimitBounds() {
        val j = journal()
        repeat(5) { j.append(DeviceEventsJournal.Types.SYNC_SKIPPED, it.toLong()) }
        assertEquals(2, j.recent(2).size)
        assertEquals(5, j.recent(100).size)
    }

    @Test
    fun capacityBoundsEnforced() {
        for (bad in listOf(9, 1001)) {
            var threw = false
            try { DeviceEventsJournal(capacity = bad) } catch (e: IllegalArgumentException) { threw = true }
            assertTrue("يجب رفض سعة " + bad, threw)
        }
    }
}
