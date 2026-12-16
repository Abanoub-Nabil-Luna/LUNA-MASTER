package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test

/**
 * اختبارات JVM نقية لمحلل JSON — بلا شبكة ولا جهاز ولا org.json.
 *
 * الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 * التشغيل المحلي: ./gradlew :app:testDebugUnitTest --tests "*JsonParserTest*"
 */
class JsonParserTest {

    // ---------- القيم الأساسية ----------

    @Test
    fun parse_nullTrueFalse() {
        assertEquals(JsonValue.JsonNull, JsonParser.parse("null"))
        assertEquals(JsonValue.JsonBool(true), JsonParser.parse("true"))
        assertEquals(JsonValue.JsonBool(false), JsonParser.parse("false"))
    }

    @Test
    fun parse_numbers() {
        assertEquals("0", (JsonParser.parse("0") as JsonValue.JsonNumber).raw)
        assertEquals("-12", (JsonParser.parse("-12") as JsonValue.JsonNumber).raw)
        assertEquals("3.25", (JsonParser.parse("3.25") as JsonValue.JsonNumber).raw)
        assertEquals("1e3", (JsonParser.parse("1e3") as JsonValue.JsonNumber).raw)
        assertEquals("2.5E-2", (JsonParser.parse("2.5E-2") as JsonValue.JsonNumber).raw)
    }

    @Test
    fun parse_numberValues() {
        assertEquals(42.0, (JsonParser.parse("42") as JsonValue.JsonNumber).toDouble(), 0.0)
        assertEquals(42L, (JsonParser.parse("42") as JsonValue.JsonNumber).toLong())
        assertEquals(0L, (JsonParser.parse("abc") as? JsonValue.JsonNumber)?.toLong() ?: 0L)
    }

    @Test
    fun parse_stringsPlainAndEscapes() {
        assertEquals("hello", (JsonParser.parse("\"hello\"") as JsonValue.JsonString).value)
        assertEquals("سطر جديد\nبعده", (JsonParser.parse("\"سطر جديد\\nبعده\"") as JsonValue.JsonString).value)
        assertEquals("tab\there", (JsonParser.parse("\"tab\\there\"") as JsonValue.JsonString).value)
        assertEquals("quote\"inside", (JsonParser.parse("\"quote\\\"inside\"") as JsonValue.JsonString).value)
        assertEquals("slash/and\\back", (JsonParser.parse("\"slash/and\\\\back\"") as JsonValue.JsonString).value)
        assertEquals("A", (JsonParser.parse("\"\\u0041\"") as JsonValue.JsonString).value)
        assertEquals("م", (JsonParser.parse("\"\\u0645\"") as JsonValue.JsonString).value)
        assertEquals("™", (JsonParser.parse("\"\\u2122\"") as JsonValue.JsonString).value)
    }

    @Test
    fun parse_surrogatePairEmoji() {
        // 🎓 = D83C DF93
        assertEquals("\uD83C\uDF93", (JsonParser.parse("\"🎓\"") as JsonValue.JsonString).value)
        assertEquals("\uD83C\uDF93", (JsonParser.parse("\"\\uD83C\\uDF93\"") as JsonValue.JsonString).value)
    }

    @Test
    fun parse_controlCharacterRejected() {
        assertFails("\"a\nb inside raw control\"")
    }

    // ---------- الكائنات والمصفوفات ----------

    @Test
    fun parse_objectAndArray() {
        val obj = JsonParser.parse("""{"a": 1, "b": [true, null]}""") as JsonValue.JsonObject
        assertEquals("1", (obj["a"] as JsonValue.JsonNumber).raw)
        val arr = obj["b"] as JsonValue.JsonArray
        assertEquals(2, arr.items.size)
        assertEquals(JsonValue.JsonBool(true), arr.items[0])
        assertEquals(JsonValue.JsonNull, arr.items[1])
    }

    @Test
    fun parse_emptyContainers() {
        assertEquals(0, (JsonParser.parse("{}") as JsonValue.JsonObject).fields.size)
        assertEquals(0, (JsonParser.parse("[]") as JsonValue.JsonArray).items.size)
    }

    @Test
    fun parse_whitespaceTolerant() {
        val obj = JsonParser.parse("""  { "x" : "y" , "z" : [ 1 ] }  """) as JsonValue.JsonObject
        assertEquals("y", (obj["x"] as JsonValue.JsonString).value)
        assertEquals(1, (obj["z"] as JsonValue.JsonArray).items.size)
    }

    @Test
    fun parse_duplicateKeyLastWins() {
        val obj = JsonParser.parse("""{"k": "first", "k": "last"}""") as JsonValue.JsonObject
        assertEquals("last", (obj["k"] as JsonValue.JsonString).value)
    }

    @Test
    fun parse_nestedWithinDepthLimit() {
        var text = "[]"
        repeat(60) { text = "[" + text + "]" }
        JsonParser.parse(text)
    }

    @Test
    fun parse_rejectsDepthOverLimit() {
        var text = "[]"
        repeat(70) { text = "[" + text + "]" }
        assertFails(text)
    }

    // ---------- الرفض الصارم ----------

    @Test
    fun parse_rejectsInvalidNumbers() {
        assertFails("01")
        assertFails("+1")
        assertFails(".5")
        assertFails("1.")
        assertFails("1e")
        assertFails("1e+")
        assertFails("-")
        assertFails("NaN")
        assertFails("Infinity")
    }

    @Test
    fun parse_rejectsMalformedStructure() {
        assertFails("")
        assertFails("{")
        assertFails("[")
        assertFails("""{"a" 1}""")
        assertFails("""{"a": "b",}""")
        assertFails("""[1,]""")
        assertFails("""{"a": }""")
        assertFails("""[,1]""")
        assertFails("""{"a": 1} extra""")
        assertFails("[1] [2]")
        assertFails("""{"a": "unterminated""")
        assertFails("""{"a" "b"}""")
        assertFails("tru")
        assertFails("nul")
        assertFails("'single'")
    }

    @Test
    fun parse_rejectsBadEscapes() {
        assertFails("\"\\x41\"")
        assertFails("\"\\u12\"")
        assertFails("\"\\uZZZZ\"")
        assertFails("\"\\uD800\"")
        assertFails("\"\\uDC00\"")
        assertFails("\"\\uD800\\u0041\"")
    }

    @Test
    fun parse_errorCarriesArabicMessageAndOffset() {
        try {
            JsonParser.parse("""{"a": 1,}""")
            fail("يجب أن يرفع استثناء")
        } catch (expected: JsonParseException) {
            assertTrue(expected.message!!.isNotBlank())
            assertTrue(expected.offset >= 0)
        }
    }

    // ---------- مساعدات JsonObject ----------

    @Test
    fun jsonObject_helpers() {
        val obj = JsonParser.parse("""{"s": "v", "b": true, "arr": [1], "n": null}""") as JsonValue.JsonObject
        assertEquals("v", obj.optString("s"))
        assertEquals("", obj.optString("missing"))
        assertEquals("fb", obj.optString("missing", "fb"))
        assertTrue(obj.optBool("b"))
        assertFalse(obj.optBool("missing"))
        assertEquals(1, obj.optArray("arr").size)
        assertEquals(0, obj.optArray("missing").size)
        assertEquals(0, obj.optArray("n").size)
        assertNull(obj["nope"])
    }

    // ---------- أدوات ----------

    private fun assertFails(text: String) {
        try {
            JsonParser.parse(text)
            fail("كان يجب رفض المدخل: " + text.take(40))
        } catch (expected: JsonParseException) {
            assertTrue(expected.message!!.isNotBlank())
        }
    }
}
