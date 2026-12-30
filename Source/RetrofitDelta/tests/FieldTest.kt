import org.retrofitdelta.field.FieldNote
import org.json.JSONObject
fun main() {
    val data = FieldNote("Harbor Point", "Alex", "2025-03-18", "HVAC", "Observed", "Check \"B2\" fan.\nGood.")
    check(JSONObject(data.encode()).getString("note") == data.note)
    check(runCatching { data.copy(date="2025-02-29").encode() }.isFailure)
    check(runCatching { data.copy(building="  ").encode() }.isFailure)
    check(runCatching { data.copy(note="").encode() }.isFailure)
    check(FieldNote.decode(data.encode()) == data)
    check(runCatching { data.copy(category="Unknown").encode() }.isFailure)
    check(runCatching { data.copy(note="a".repeat(2001)).encode() }.isFailure)
    check(FieldNote.decode(data.copy(note="ঢাকা · test").encode()).note == "ঢাকা · test")
    println(data.encode())
}
