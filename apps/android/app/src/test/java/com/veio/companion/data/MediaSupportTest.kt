package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

/**
 * اختبارات JVM نقية لأدوات الوسائط (تواقيع سحرية وتنسيق).
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*MediaSupportTest*"
 */
class MediaSupportTest {

    private fun bytes(vararg values: Int): ByteArray = ByteArray(values.size) { values[it].toByte() }
    private fun ascii(text: String): ByteArray = text.toByteArray(Charsets.US_ASCII)

    // ---------- تواقيع الأنواع ----------

    @Test
    fun sniff_jpeg() {
        assertEquals("image/jpeg", MediaSupport.sniffMime(bytes(0xFF, 0xD8, 0xFF, 0xE0, 0x00)))
        assertNull(MediaSupport.sniffMime(bytes(0xFF, 0xD8, 0x00)))
    }

    @Test
    fun sniff_png() {
        assertEquals(
            "image/png",
            MediaSupport.sniffMime(bytes(0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, 0x00))
        )
        assertNull(MediaSupport.sniffMime(bytes(0x89, 0x50, 0x4E, 0x47, 0x00)))
    }

    @Test
    fun sniff_webp() {
        val riff = ascii("RIFF") + bytes(0x00, 0x00, 0x00, 0x00) + ascii("WEBP")
        assertEquals("image/webp", MediaSupport.sniffMime(riff))
    }

    @Test
    fun sniff_wav() {
        val riff = ascii("RIFF") + bytes(0x24, 0x00, 0x00, 0x00) + ascii("WAVE")
        assertEquals("audio/wav", MediaSupport.sniffMime(riff))
    }

    @Test
    fun sniff_riffUnknownKindIsNull() {
        val riff = ascii("RIFF") + bytes(0x00, 0x00, 0x00, 0x00) + ascii("ACON")
        assertNull(MediaSupport.sniffMime(riff))
    }

    @Test
    fun sniff_pdf() {
        assertEquals("application/pdf", MediaSupport.sniffMime(ascii("%PDF-1.7 rest")))
        assertNull(MediaSupport.sniffMime(ascii("%PDG-1.7")))
    }

    @Test
    fun sniff_ogg() {
        assertEquals("audio/ogg", MediaSupport.sniffMime(ascii("OggS" + "\u0000" + "more-data")))
    }

    @Test
    fun sniff_mp4AndM4a() {
        val header = bytes(0x00, 0x00, 0x00, 0x20) + ascii("ftyp") + ascii("M4A ")
        assertEquals("audio/mp4", MediaSupport.sniffMime(header))
        val mp4 = bytes(0x00, 0x00, 0x00, 0x18) + ascii("ftyp") + ascii("isom")
        assertEquals("audio/mp4", MediaSupport.sniffMime(mp4))
    }

    @Test
    fun sniff_mp3_id3AndSync() {
        assertEquals("audio/mpeg", MediaSupport.sniffMime(ascii("ID3" + "\u0003" + "rest")))
        assertEquals("audio/mpeg", MediaSupport.sniffMime(bytes(0xFF, 0xFB, 0x90, 0x00)))
        assertEquals("audio/mpeg", MediaSupport.sniffMime(bytes(0xFF, 0xE3, 0x10, 0x20)))
        assertNull(MediaSupport.sniffMime(bytes(0xFF, 0x10, 0x90, 0x00)))
    }

    @Test
    fun sniff_unknownAndShortInputs() {
        assertNull(MediaSupport.sniffMime(ByteArray(0)))
        assertNull(MediaSupport.sniffMime(bytes(0x01, 0x02, 0x03)))
        assertNull(MediaSupport.sniffMime(ascii("just plain text file content here")))
    }

    // ---------- حدود الأحجام الخام ----------

    @Test
    fun maxRawBytes_matchesDocumentedClientLimits() {
        assertEquals(3L * 1024 * 1024, MediaSupport.maxRawBytesFor("image/jpeg"))
        assertEquals(3L * 1024 * 1024, MediaSupport.maxRawBytesFor("image/png"))
        assertEquals(3L * 1024 * 1024, MediaSupport.maxRawBytesFor("image/webp"))
        assertEquals(7L * 1024 * 1024, MediaSupport.maxRawBytesFor("application/pdf"))
        assertEquals(3L * 1024 * 1024, MediaSupport.maxRawBytesFor("audio/ogg"))
        assertNull(MediaSupport.maxRawBytesFor("application/zip"))
        assertNull(MediaSupport.maxRawBytesFor(""))
    }

    // ---------- التنسيق ----------

    @Test
    fun humanBytes_boundaries() {
        assertEquals("0 بايت", MediaSupport.humanBytes(0L))
        assertEquals("1023 بايت", MediaSupport.humanBytes(1023L))
        assertEquals("1 كيلوبايت", MediaSupport.humanBytes(1024L))
        assertEquals("1.5 كيلوبايت", MediaSupport.humanBytes(1536L))
        assertEquals("1 ميجابايت", MediaSupport.humanBytes(1024L * 1024))
        assertEquals("3 ميجابايت", MediaSupport.humanBytes(3L * 1024 * 1024))
        assertEquals("1 جيجابايت", MediaSupport.humanBytes(1024L * 1024 * 1024))
        assertEquals("0 بايت", MediaSupport.humanBytes(-5L))
    }

    @Test
    fun formatDurationMs_boundaries() {
        assertEquals("0:00", MediaSupport.formatDurationMs(0L))
        assertEquals("0:59", MediaSupport.formatDurationMs(59_000L))
        assertEquals("1:00", MediaSupport.formatDurationMs(60_000L))
        assertEquals("10:00", MediaSupport.formatDurationMs(600_000L))
        assertEquals("1:02:03", MediaSupport.formatDurationMs(3723_000L))
        assertEquals("0:00", MediaSupport.formatDurationMs(-100L))
    }

    private operator fun ByteArray.plus(other: ByteArray): ByteArray {
        val out = ByteArray(this.size + other.size)
        this.copyInto(out, 0)
        other.copyInto(out, this.size)
        return out
    }
}
