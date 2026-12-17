package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class VoiceUploadPolicyTest {

    @Test
    fun plansValidVoiceFile() {
        val plan = VoiceUploadPolicy.plan("note.m4a", 75, 1024L)
        assertEquals("note.m4a", plan.fileName)
        assertEquals(3, plan.parts.size)
        assertEquals(Pair(0, 30), plan.parts[0])
        assertEquals(Pair(60, 75), plan.parts[2])
    }

    @Test
    fun exactMaxDurationAndBytesPass() {
        val plan = VoiceUploadPolicy.plan("note.ogg", 120, VoiceUploadPolicy.MAX_BYTES)
        assertEquals(4, plan.parts.size)
        assertEquals(Pair(90, 120), plan.parts[3])
    }

    @Test
    fun rejectsOverDuration() {
        assertThrows(IllegalArgumentException::class.java) {
            VoiceUploadPolicy.plan("note.m4a", 121, 100L)
        }
    }

    @Test
    fun rejectsOverBytes() {
        assertThrows(IllegalArgumentException::class.java) {
            VoiceUploadPolicy.plan("note.m4a", 60, VoiceUploadPolicy.MAX_BYTES + 1)
        }
    }

    @Test
    fun rejectsNonPositiveInputs() {
        assertThrows(IllegalArgumentException::class.java) {
            VoiceUploadPolicy.plan("note.m4a", 0, 100L)
        }
        assertThrows(IllegalArgumentException::class.java) {
            VoiceUploadPolicy.plan("note.m4a", 60, 0L)
        }
        assertThrows(IllegalArgumentException::class.java) {
            VoiceUploadPolicy.plan("note.m4a", -5, 100L)
        }
    }

    @Test
    fun rejectsDisallowedFormats() {
        assertThrows(IllegalArgumentException::class.java) {
            VoiceUploadPolicy.plan("note.mp3", 60, 100L)
        }
        assertThrows(IllegalArgumentException::class.java) {
            VoiceUploadPolicy.plan("note", 60, 100L)
        }
    }

    @Test
    fun acceptsAllAllowedFormatsCaseInsensitive() {
        for (extension in VoiceUploadPolicy.ALLOWED_EXTENSIONS) {
            val plan = VoiceUploadPolicy.plan("NOTE." + extension.uppercase(), 30, 100L)
            assertEquals("NOTE." + extension.uppercase(), plan.fileName)
        }
    }

    @Test
    fun rejectsPathLikeNames() {
        assertThrows(IllegalArgumentException::class.java) {
            VoiceUploadPolicy.plan("dir/note.m4a", 60, 100L)
        }
        assertThrows(IllegalArgumentException::class.java) {
            VoiceUploadPolicy.plan("..\\note.m4a", 60, 100L)
        }
        assertThrows(IllegalArgumentException::class.java) {
            VoiceUploadPolicy.plan("  ", 60, 100L)
        }
    }

    @Test
    fun partBoundariesValidation() {
        assertThrows(IllegalArgumentException::class.java) {
            VoiceUploadPolicy.partBoundaries(0)
        }
        assertThrows(IllegalArgumentException::class.java) {
            VoiceUploadPolicy.partBoundaries(60, partSeconds = 4)
        }
    }

    @Test
    fun describeIsDeterministic() {
        val plan = VoiceUploadPolicy.plan("note.m4a", 75, 1024L)
        val first = VoiceUploadPolicy.describe(plan)
        val second = VoiceUploadPolicy.describe(plan)
        assertEquals(first, second)
        assertEquals("note.m4a 75s 3 parts to 75", first)
    }
}
