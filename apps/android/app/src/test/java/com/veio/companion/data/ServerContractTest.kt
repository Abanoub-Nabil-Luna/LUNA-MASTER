package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** Contract checks against the endpoint catalogue and the companion's public limits. */
class ServerContractTest {

    private val serverPaths: Map<String, Set<String>> = mapOf(
        "/v1/notify" to setOf("POST"),
        "/v1/memory/search" to setOf("GET"),
        "/v1/history" to setOf("GET"),
        "/v1/voice" to setOf("POST"),
        "/v1/notifications" to setOf("GET"),
        "/v1/study/sync" to setOf("GET", "POST"),
        "/v1/pc/status" to setOf("GET")
    )

    private val defaultScopes = setOf(
        "messages:read", "messages:send", "voice:send", "events:send", "history:read"
    )
    private val ownerGrantedScopes = setOf("attachments:send", "notifications:read")

    @Test
    fun catalogCoversEveryServerPath() {
        val catalogPaths = LocalEndpointCatalog.CATALOG.map { it.route }.toSet()
        assertEquals(serverPaths.keys, catalogPaths)
    }

    @Test
    fun catalogMethodsMatchServerMethods() {
        for (endpoint in LocalEndpointCatalog.CATALOG) {
            assertTrue(
                "HTTP method not declared for ${endpoint.route}",
                serverPaths[endpoint.route]?.contains(endpoint.method) == true
            )
        }
    }

    @Test
    fun endpointScopesAreExplicitWhenRequired() {
        for (endpoint in LocalEndpointCatalog.CATALOG) {
            val scope = endpoint.requiredScope
            assertTrue(
                "Blank required scope for ${endpoint.route}",
                scope == null || scope.isNotBlank()
            )
        }
    }

    @Test
    fun defaultScopesNeverOverlapOwnerGranted() {
        assertTrue((defaultScopes intersect ownerGrantedScopes).isEmpty())
    }

    @Test
    fun ownerGrantedNotificationsScopeIsNotDefault() {
        val notifications = LocalEndpointCatalog.CATALOG.single {
            it.route == "/v1/notifications"
        }
        assertEquals("notifications:read", notifications.requiredScope)
        assertFalse(defaultScopes.contains(notifications.requiredScope ?: ""))
    }

    @Test
    fun scopeNamesUseKnownConvention() {
        val legacyAliases = setOf("chat", "history")
        for (endpoint in LocalEndpointCatalog.CATALOG) {
            val scope = endpoint.requiredScope ?: continue
            assertTrue(
                "Unexpected scope format: $scope",
                scope in legacyAliases || scope.count { it == ':' } == 1
            )
        }
    }

    @Test
    fun voiceContractMatchesClientLimits() {
        assertEquals(600_000L, VoiceRecorderStateMachine.MAX_DURATION_MS)
        assertEquals(4L * 1024 * 1024, VoiceDraftManager.Config().maxRawBytes)
    }

    @Test
    fun textContractMatchesServerLimit() {
        assertEquals(4000, ChatSessionStore.MAX_TEXT_CHARS)
    }

    @Test
    fun attachmentContractMatchesClientLimits() {
        assertEquals(4, UploadPayloadBuilder.Config().maxImages)
        assertEquals(4L * 1024 * 1024, UploadPayloadBuilder.Config().maxImageB64Bytes)
        assertEquals(20L * 1024 * 1024, AttachmentUploadPipeline.MAX_BATCH_BODY_BYTES)
    }

    @Test
    fun schedulerBatteryFloorIsBounded() {
        assertEquals(20, SyncScheduler.Config().lowBatteryPercent)
    }

    @Test
    fun pairingAlphabetMatchesServerExclusion() {
        val serverExcluded = setOf('I', '1', 'O', '0')
        assertTrue(PairingCodeEntry.ALPHABET.none { it in serverExcluded })
        assertEquals(6, PairingCodeEntry.CODE_LENGTH)
    }

    @Test
    fun catalogContainsOnlyRelativeRoutes() {
        for (endpoint in LocalEndpointCatalog.CATALOG) {
            assertTrue(endpoint.route.startsWith("/"))
            assertFalse(endpoint.route.startsWith("http://", ignoreCase = true))
            assertFalse(endpoint.route.startsWith("https://", ignoreCase = true))
            assertFalse(endpoint.route.contains(".."))
        }
    }

    @Test
    fun everyEndpointHasADescription() {
        for (endpoint in LocalEndpointCatalog.CATALOG) {
            assertTrue(endpoint.description.isNotBlank())
        }
    }
}
