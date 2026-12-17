package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ArabicNumberFormatterTest {

    private val f = ArabicNumberFormatter()

    @Test
    fun arabicDigits() {
        assertEquals("١٢٣", f.digits(123))
        assertEquals("٠", f.digits(0))
    }

    @Test
    fun westernOption() {
        val w = ArabicNumberFormatter(useArabicDigits = false)
        assertEquals("123", w.digits(123))
        assertEquals("5 ك.ب", w.size(5120))
    }

    @Test
    fun sizes() {
        assertEquals("٥٠٠ بايت", f.size(500))
        assertEquals("٢ ك.ب", f.size(2048))
        assertEquals("٣ م.ب", f.size(3L * 1024 * 1024))
        assertEquals("—", f.size(-1))
    }

    @Test
    fun percent() {
        assertEquals("٥٠٪", f.percent(50))
        assertEquals("١٠٠٪", f.percent(100))
    }

    @Test(expected = IllegalArgumentException::class)
    fun badPercentThrows() {
        f.percent(150)
    }

    @Test
    fun datePadded() {
        assertEquals("٢٠٢٦/٠٢/٠٥", f.date(2026, 2, 5))
    }
}

class RelativeTimeFormatterTest {

    private val day = 24L * 60 * 60 * 1000

    @Test
    fun granularTexts() {
        val f = RelativeTimeFormatter()
        assertEquals("الآن", f.format(1000, 1000))
        assertEquals("قبل دقيقة", f.format(0, 60_000))
        assertEquals("قبل دقيقتين", f.format(0, 120_000))
        assertEquals("قبل 5 دقائق", f.format(0, 5 * 60_000))
        assertEquals("قبل ساعة", f.format(0, 3_600_000))
        assertEquals("قبل ساعتين", f.format(0, 2 * 3_600_000))
        assertEquals("قبل 5 ساعات", f.format(0, 5 * 3_600_000))
        assertEquals("أمس", f.format(0, day))
        assertEquals("قبل يومين", f.format(0, 2 * day))
        assertEquals("قبل 5 أيام", f.format(0, 5 * day))
    }

    @Test
    fun beyondMaxRelative() {
        val f = RelativeTimeFormatter(maxRelativeDays = 7)
        assertEquals("قبل أكثر من 7 أيام", f.format(0, 30 * day))
    }

    @Test
    fun futureClampedToNow() {
        val f = RelativeTimeFormatter()
        assertEquals("الآن", f.format(2000, 1000))
    }

    @Test
    fun needsSoonUpdate() {
        val f = RelativeTimeFormatter()
        assertTrue(f.needsSoonUpdate(90_000, 100_000))  // ضمن أول دقيقة
        assertFalse(f.needsSoonUpdate(0, 120_000))
    }
}
