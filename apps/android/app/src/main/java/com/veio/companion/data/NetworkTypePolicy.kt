package com.veio.companion.data

/**
 * سياسة نوع الشبكة: واي فاي/خلوي/مقنّن/بلا شبكة، وما يُسمح
 * لكل نوع (رفع كبير، معاينة، مزامنة) — قرار محلي صرف.
 */
class NetworkTypePolicy {
    enum class Net { WIFI, CELLULAR, METERED_WIFI, NONE }

    var allowLargeUploadOnCellular: Boolean = false
        private set
    var largeUploadThresholdBytes: Long = 5L * 1024 * 1024
        private set

    fun configure(cellularLarge: Boolean, thresholdBytes: Long): Boolean {
        if (thresholdBytes <= 0) return false
        allowLargeUploadOnCellular = cellularLarge
        largeUploadThresholdBytes = thresholdBytes
        return true
    }

    fun canUpload(net: Net, bytes: Long): Boolean = when (net) {
        Net.NONE -> false
        Net.WIFI -> true
        Net.METERED_WIFI -> bytes <= largeUploadThresholdBytes
        Net.CELLULAR -> allowLargeUploadOnCellular && bytes <= largeUploadThresholdBytes
    }

    fun canSync(net: Net): Boolean = net != Net.NONE

    fun canPreview(net: Net, bytes: Long): Boolean = when (net) {
        Net.NONE -> false
        Net.WIFI -> true
        else -> bytes <= 2L * 1024 * 1024
    }

    /** وصف عربي للشبكة للعرض. */
    fun describe(net: Net): String = when (net) {
        Net.WIFI -> "واي فاي"
        Net.CELLULAR -> "بيانات خلوية"
        Net.METERED_WIFI -> "واي فاي مقنّن"
        Net.NONE -> "بلا اتصال"
    }
}
