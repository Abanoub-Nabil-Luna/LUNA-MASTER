package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ChatExportModelExportApiTest {

    @Test
    fun exportOrdersByTime() {
        val m = ChatExportModel()
        val msgs = listOf(
            ChatExportModel.Msg("2", "أحمد", "ثانيًا", 2000),
            ChatExportModel.Msg("1", "سارة", "أولًا", 1000)
        )
        val out = m.export(msgs, "تجربة")!!
        assertTrue(out.startsWith("تصدير: تجربة | عدد الرسائل: 2"))
        assertTrue(out.indexOf("أولًا") < out.indexOf("ثانيًا"))
    }

    @Test
    fun emptyReturnsNull() {
        val m = ChatExportModel()
        assertNull(m.export(emptyList(), "فارغة"))
    }

    @Test
    fun fileNameSanitized() {
        val m = ChatExportModel()
        val name = m.suggestedFileName("محادثة: مع/سطر\\خاص", 123L)
        assertFalse(name.contains(':'))
        assertFalse(name.contains('/'))
        assertTrue(name.endsWith("_123.txt"))
        assertEquals("chat_5.txt", m.suggestedFileName("   ", 5L))
    }
}

class BackupRestoreUiModelTest {

    @Test
    fun planLookup() {
        val b = BackupRestoreUiModel()
        assertEquals("الرسائل + الإعدادات", b.describe("light"))
        assertEquals("الرسائل + المرفقات + الإعدادات", b.describe("full"))
        assertEquals("الرسائل", b.describe("messages_only"))
        assertNull(b.describe("nope"))
    }

    @Test
    fun passphraseRules() {
        val b = BackupRestoreUiModel()
        assertFalse(b.validatePassphrase("short1"))
        assertFalse(b.validatePassphrase("nodigitshere"))
        assertFalse(b.validatePassphrase("طويل".repeat(30) + "1"))
        assertTrue(b.validatePassphrase("goodpass1"))
    }

    @Test
    fun stateMachine() {
        val b = BackupRestoreUiModel()
        assertFalse(b.start("full", "bad")) // كلمة مرور رديئة
        assertTrue(b.start("full", "goodpass1"))
        assertFalse(b.start("full", "goodpass1")) // قيد التشغيل
        b.complete(true)
        assertEquals(BackupRestoreUiModel.OpState.DONE, b.state)
        b.reset()
        assertEquals(BackupRestoreUiModel.OpState.IDLE, b.state)
        assertTrue(b.start("light", "goodpass1"))
        b.complete(false)
        assertEquals(BackupRestoreUiModel.OpState.FAILED, b.state)
    }
}
