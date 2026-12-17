package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class TelemetryOptOutTest {

    private val t = TelemetryOptOut()

    @Test
    fun localhostAllowed() {
        for (url in listOf(
            "http://localhost:8765/v1/ping",
            "http://127.0.0.1:8765/v1/messages",
            "http://192.168.1.50:8080/v1/attachments",
            "http://10.0.0.5/v1/voice",
            "http://172.16.3.4/v1/ping",
            "http://100.64.0.2:8765/v1/notifications"
        )) {
            val v = t.allowsUrl(url)
            assertTrue("يجب السماح: " + url, v.allowed)
        }
    }

    @Test
    fun externalHostsRejected() {
        for (url in listOf(
            "https://google.com",
            "https://api.telemetry.io/collect",
            "http://firebase.google.com/ping",
            "https://8.8.8.8/dns",
            "http://sentry.io/events"
        )) {
            val v = t.allowsUrl(url)
            assertFalse("يجب الرفض: " + url, v.allowed)
            assertTrue(v.reason.contains("مرفوض"))
        }
    }

    @Test
    fun malformedUrlRejected() {
        assertFalse(t.allowsUrl("").allowed)
        assertFalse(t.allowsUrl("not a url").allowed)
    }

    @Test
    fun statementMentionsLocalOnly() {
        val s = t.privacyStatement()
        assertTrue(s.contains("لا يرسل"))
        assertTrue(s.contains("خارجي"))
        assertTrue(s.contains("إذنك"))
    }

    @Test
    fun statusLines() {
        assertTrue(t.statusLine(0).contains("لا محاولات"))
        assertTrue(t.statusLine(3).contains("3 محاولة"))
    }
}

class CompanionReleaseNotesModelTest {

    private val r = CompanionReleaseNotesModel()

    @Test
    fun bulletsSplitAndCleaned() {
        val b = r.bullets("- إضافة مرفقات\n- إصلاح توقيت المزامنة")
        assertEquals(listOf("إضافة مرفقات", "إصلاح توقيت المزامنة"), b)
    }

    @Test
    fun technicalPathsShortened() {
        val b = r.cleanBullet("تحسين modules/core/loky_link_uploads.py")
        assertEquals("loky_link_uploads.py", b)
    }

    @Test
    fun longBulletCapped() {
        val b = r.cleanBullet("ط".repeat(100))
        assertEquals(70, b.length)
    }

    @Test
    fun asteriskAndTabsCleaned() {
        assertEquals("بند", r.cleanBullet("* بند"))
        assertEquals("بند", r.cleanBullet("\tبند"))
    }

    @Test
    fun emptyLinesDropped() {
        val b = r.bullets("أول\n\nثانٍ\n   ")
        assertEquals(listOf("أول", "ثانٍ"), b)
    }

    @Test
    fun maxBulletsEnforced() {
        val raw = (1..10).joinToString("\n") { "بند $it" }
        assertEquals(5, r.bullets(raw).size)
    }

    @Test
    fun buildMapsVersions() {
        val notes = r.build(listOf(
            "1.1" to "مرفقات\nمزامنة أسرع",
            "1.0" to "أول إصدار"
        ))
        assertEquals(2, notes.size)
        assertEquals("1.1", notes[0].version)
        assertEquals(2, notes[0].bullets.size)
        assertEquals(listOf("أول إصدار"), notes[1].bullets)
    }

    @Test
    fun renderFormats() {
        val notes = r.build(listOf("1.0" to "أول إصدار\nإقران بخطوات"))
        val text = r.render(notes)
        assertTrue(text.startsWith("1.0"))
        assertTrue(text.contains("• أول إصدار"))
        assertTrue(text.contains("• إقران بخطوات"))
    }

    @Test
    fun customBulletLimit() {
        val r2 = CompanionReleaseNotesModel(maxBullets = 3)
        val raw = (1..5).joinToString("\n") { "بند $it" }
        assertEquals(3, r2.bullets(raw).size)
    }

    @Test
    fun badLimitRejected() {
        try {
            CompanionReleaseNotesModel(maxBullets = 0)
            throw AssertionError("كان يجب أن يرفض 0")
        } catch (e: IllegalArgumentException) {
            assertTrue(e.message!!.contains("1..20"))
        }
    }
}
