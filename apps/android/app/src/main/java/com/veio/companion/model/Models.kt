package com.veio.companion.model

data class ChatMessage(val role: String, val content: String)
data class DevicePermissions(val deviceId: String, val scopes: Set<String>)
data class PcStatus(val enabled: Boolean, val globalEnabled: Boolean, val deviceAllowed: Boolean)
