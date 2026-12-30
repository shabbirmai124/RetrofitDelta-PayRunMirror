package org.retrofitdelta.field

import org.json.JSONObject
import java.time.LocalDate

val categories = listOf("HVAC", "Lighting", "Solar", "Meter", "Envelope", "Other")
val statuses = listOf("Follow up", "Observed", "Resolved")

data class FieldNote(
    val building: String,
    val inspector: String,
    val date: String,
    val category: String,
    val status: String,
    val note: String
) {
    companion object {
        fun decode(raw: String): FieldNote {
            require('\u0000' !in raw) { "Invalid visit data." }
            val parser = org.json.JSONTokener(raw)
            val v = parser.nextValue() as? JSONObject ?: error("Invalid visit data.")
            while (parser.more()) {
                require(parser.next() in " \t\r\n") { "Unexpected content after visit." }
            }
            fun text(key: String) = v.get(key) as? String ?: error("Invalid visit field")
            return FieldNote(text("building"), text("inspector"), text("date"),
                text("category"), text("status"), text("note")).also { it.validate() }
        }
    }
    private fun validate() {
        // Invalid UTF-16 can turn into a replacement character on UTF-8 export.
        require(listOf(building, inspector, note).all {
            '\u0000' !in it && Charsets.UTF_8.newEncoder().canEncode(it)
        }) { "Check for invalid text in the visit." }
        require(building.trim().length in 1..100) { "Enter the building name (1–100 characters)." }
        require(inspector.trim().length in 1..100) { "Enter your name (1–100 characters)." }
        require(note.trim().length in 1..2000) { "Enter a finding (1–2,000 characters)." }
        require(category in categories && status in statuses)
        require(date.matches(Regex("[0-9]{4}-[0-9]{2}-[0-9]{2}")) &&
            runCatching { LocalDate.parse(date).year in 1..9999 }.getOrDefault(false)) {
            "Enter a valid date in YYYY-MM-DD format."
        }
    }
    fun encode(): String {
        validate()
        return JSONObject()
            .put("building",building.trim()).put("inspector",inspector.trim())
            .put("date",date).put("category",category).put("status",status)
            .put("note",note.trim()).toString(2)
    }
}
