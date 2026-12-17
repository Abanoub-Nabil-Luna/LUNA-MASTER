package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ServerHealthViewModelTest {

    @Test
    fun codesMapToStates() {
        val vm = ServerHealthViewModel()
        assertTrue(vm.update("ok", emptyList(), 0))
        assertEquals(ServerHealthViewModel.UiState.OK, vm.state)
        assertTrue(vm.update("down", emptyList(), 20_000))
        assertEquals(ServerHealthViewModel.UiState.DOWN, vm.state)
    }

    @Test
    fun unknownCode() {
        val vm = ServerHealthViewModel()
        assertTrue(vm.update("weird", emptyList(), 0))
        assertEquals(ServerHealthViewModel.UiState.UNKNOWN, vm.state)
    }

    @Test
    fun refreshThrottle() {
        val vm = ServerHealthViewModel(minRefreshMs = 10_000)
        assertTrue(vm.update("ok", emptyList(), 0))
        assertFalse(vm.update("down", emptyList(), 5_000)) // مبكر جدًا
        assertTrue(vm.update("down", emptyList(), 10_000))
        assertEquals(ServerHealthViewModel.UiState.DOWN, vm.state)
    }

    @Test
    fun detailsOnlyForDegraded() {
        val vm = ServerHealthViewModel()
        vm.update("degraded", listOf("مساحة منخفضة", "", "أخطاء متكررة"), 0)
        assertTrue(vm.showDetails())
        assertEquals(listOf("مساحة منخفضة", "أخطاء متكررة"), vm.detailsLines())
        vm.update("ok", listOf("لا شيء"), 20_000)
        assertFalse(vm.showDetails())
    }

    @Test
    fun suggestedActions() {
        val vm = ServerHealthViewModel()
        assertEquals("بانتظار أول فحص…", vm.suggestedAction())
        vm.update("down", emptyList(), 0)
        assertEquals("شغّل الخادم المحلي على الكمبيوتر", vm.suggestedAction())
    }
}

class StatusDotModelTest {

    @Test
    fun eventAndPulse() {
        val d = StatusDotModel(pulseMs = 3000)
        assertFalse(d.pulsing(100))
        assertTrue(d.onEvent("green", 1000))
        assertTrue(d.pulsing(2000))
        assertFalse(d.pulsing(5000))
    }

    @Test
    fun invalidColorRejected() {
        val d = StatusDotModel()
        assertFalse(d.onEvent("purple", 0))
        assertEquals("gray", d.color(1))
    }

    @Test
    fun pulsePhases() {
        val d = StatusDotModel()
        d.onEvent("red", 0)
        assertEquals(1, d.pulsePhase(100))
        assertEquals(2, d.pulsePhase(400))
        assertEquals(3, d.pulsePhase(700))
        assertEquals(1, d.pulsePhase(1000)) // دورة جديدة
        assertEquals(0, d.pulsePhase(10_000)) // انتهى النبض
    }
}
