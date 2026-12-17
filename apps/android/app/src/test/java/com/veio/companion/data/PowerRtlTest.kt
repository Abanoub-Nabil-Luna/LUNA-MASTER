package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** اختبارات JVM النقية لبوابة البطارية واتجاه RTL. */
class PowerRtlTest {

    // ——— BatterySaverGateModel ———

    @Test
    fun chargingAlwaysAllows() {
        val g = BatterySaverGateModel()
        assertEquals(
            BatterySaverGateModel.Decision.ALLOW,
            g.allowSync(5, BatterySaverGateModel.PowerState.CHARGING, false)
        )
    }

    @Test
    fun powerSaverBlocksBackground() {
        val g = BatterySaverGateModel()
        assertEquals(
            BatterySaverGateModel.Decision.BLOCK,
            g.allowSync(80, BatterySaverGateModel.PowerState.POWER_SAVER, false)
        )
        assertEquals(
            BatterySaverGateModel.Decision.ALLOW,
            g.allowSync(80, BatterySaverGateModel.PowerState.POWER_SAVER, true)
        )
    }

    @Test
    fun lowBatteryBlocksMediumDefers() {
        val g = BatterySaverGateModel()
        assertEquals(
            BatterySaverGateModel.Decision.BLOCK,
            g.allowSync(10, BatterySaverGateModel.PowerState.NORMAL, false)
        )
        assertEquals(
            BatterySaverGateModel.Decision.DEFER,
            g.allowSync(20, BatterySaverGateModel.PowerState.NORMAL, false)
        )
        assertEquals(
            BatterySaverGateModel.Decision.ALLOW,
            g.allowSync(20, BatterySaverGateModel.PowerState.NORMAL, true)
        )
    }

    @Test
    fun heavyUploadStricterThanSync() {
        val g = BatterySaverGateModel()
        assertFalse(g.allowHeavyUpload(20, BatterySaverGateModel.PowerState.NORMAL))
        assertTrue(g.allowHeavyUpload(50, BatterySaverGateModel.PowerState.NORMAL))
    }

    @Test(expected = IllegalArgumentException::class)
    fun percentOutOfRangeRejected() {
        BatterySaverGateModel().allowSync(150, BatterySaverGateModel.PowerState.NORMAL, false)
    }

    // ——— LocaleRtlModel ———

    @Test
    fun arabicIsRtl() {
        val r = LocaleRtlModel()
        assertTrue(r.isRtl("ar"))
        assertTrue(r.isRtl("ar-EG"))
        assertTrue(r.isRtl("ar_EG"))
    }

    @Test
    fun englishIsNotRtl() {
        val r = LocaleRtlModel()
        assertFalse(r.isRtl("en"))
        assertFalse(r.isRtl("en-US"))
    }

    @Test
    fun alignmentFollowsDirection() {
        val r = LocaleRtlModel()
        assertEquals("يمين", r.textAlign("ar"))
        assertEquals("يسار", r.textAlign("en"))
        assertEquals("سهم لليمين", r.backArrowDirection("ar"))
    }

    @Test
    fun dialogOrderMirrors() {
        val r = LocaleRtlModel()
        assertTrue(r.dialogOrder("fa").contains("إلغاء يمينًا"))
        assertTrue(r.dialogOrder("de").contains("إلغاء يسارًا"))
    }

    @Test
    fun mixedNumbersKeepOrder() {
        val r = LocaleRtlModel()
        assertEquals("الطلب 42", r.mixedNumberOrder("الطلب", "42"))
    }
}
