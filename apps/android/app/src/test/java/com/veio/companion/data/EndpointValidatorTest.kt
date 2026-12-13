package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class EndpointValidatorTest {
    @Test
    fun normalizesHttpsOrigin() {
        assertEquals(
            "https://veio.example.net:8765",
            EndpointValidator.normalize(" https://veio.example.net:8765/ ")
        )
    }

    @Test
    fun rejectsPlainHttp() {
        assertThrows(IllegalArgumentException::class.java) {
            EndpointValidator.normalize("http://192.168.1.20:8765")
        }
    }

    @Test
    fun rejectsEmbeddedCredentials() {
        assertThrows(IllegalArgumentException::class.java) {
            EndpointValidator.normalize("https://user:password@veio.example.net")
        }
    }

    @Test
    fun rejectsApiPathAndQuery() {
        assertThrows(IllegalArgumentException::class.java) {
            EndpointValidator.normalize("https://veio.example.net/v1")
        }
        assertThrows(IllegalArgumentException::class.java) {
            EndpointValidator.normalize("https://veio.example.net?token=secret")
        }
    }
}
