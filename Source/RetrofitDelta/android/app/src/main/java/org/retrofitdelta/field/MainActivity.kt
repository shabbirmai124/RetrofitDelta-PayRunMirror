package org.retrofitdelta.field

import android.app.Activity
import android.app.AlertDialog
import android.app.DatePickerDialog
import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.text.InputFilter
import android.view.View
import android.widget.*
import java.time.LocalDate

class MainActivity : Activity() {
    private lateinit var column: LinearLayout
    private lateinit var scroll: ScrollView
    private val drafts by lazy { getSharedPreferences("draft", MODE_PRIVATE) }
    private val history by lazy { getSharedPreferences("visits", MODE_PRIVATE) }
    private val fields = mutableMapOf<String, EditText>()
    private val choices = mutableMapOf<String, Spinner>()
    private var pending: String? = null
    private var pendingReport = false
    private var checking = false
    private val green = Color.rgb(0,118,82)
    private fun dp(n: Int) = (resources.displayMetrics.density * n).toInt()

    private fun label(text: String, size: Float = 14f) {
        column.addView(TextView(this).apply {
            setText(text)
            textSize = size
            setTextColor(Color.rgb(15, 69, 53))
            setPadding(0, dp(14), 0, dp(4))
        })
    }
    private fun action(title: String, primary: Boolean = false, call: () -> Unit) {
        column.addView(Button(this).apply {
            text = title
            setAllCaps(false)
            if(primary) {
                setBackgroundColor(green)
                setTextColor(Color.WHITE)
            } else setTextColor(green)
            setOnClickListener { call() }
        }, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(8) })
    }
    private fun field(key: String, initial: String = "", lines: Int = 1): EditText {
        label(key)
        return EditText(this).also {
            val stored = drafts.all[key] as? String
            val restored = if (key == "Visit date") {
                stored?.takeIf { value ->
                    value.length == 10 && runCatching {
                        LocalDate.parse(value).year in 1..9999
                    }.getOrDefault(false)
                }
            } else stored
            it.setText(restored ?: initial)
            it.setSingleLine(lines == 1)
            it.minLines = lines
            // Do not silently keep the prefix of a long pasted name or finding.
            // Reject extremely large edits as a whole to keep the draft bounded.
            it.filters = arrayOf(InputFilter { _, start, end, dest, a, b ->
                if (dest.length - (b - a) + (end - start) > 16384) {
                    message("Text too long. Shorten it before pasting.")
                    dest.subSequence(a, b)
                } else null
            })
            it.contentDescription = key
            fields[key] = it
            column.addView(it)
        }
    }
    private fun choice(key: String, items: List<String>): Spinner {
        label(key)
        return Spinner(this).also {
            it.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item, items)
            it.setSelection(((drafts.all[key] as? Int) ?: 0).takeIf { i -> i in items.indices } ?: 0)
            it.contentDescription = key
            choices[key] = it
            column.addView(it)
        }
    }
    private fun message(text: String) = Toast.makeText(this, text, Toast.LENGTH_LONG).show()

    private fun runChecks() {
        if (checking) return
        checking = true
        val app = applicationContext
        FieldIO.worker.execute {
            val result = runCatching { DeviceCheck.run(app) }.getOrNull()
            runOnUiThread {
                checking = false
                if (isFinishing || isDestroyed) return@runOnUiThread
                if (result == null) {
                    message("Could not complete the device check.")
                    return@runOnUiThread
                }
                val checks = result.getJSONObject("checks")
                val details = checks.keys().asSequence().joinToString("\n") { key ->
                    key.replace('_',' ') + "  ·  " + checks.getString(key)
                }
                AlertDialog.Builder(this)
                    .setTitle("Device check  ·  " + result.getInt("passed") + " of " + result.getInt("total") + " passed")
                    .setMessage(details + "\n\nThe report includes the Android API level, time, app details and checks. It excludes your visits. Saving a report tests the file picker separately.")
                    .setNegativeButton("Close",null)
                    .setPositiveButton("Save report") { _, _ -> export(result.toString(2),true) }
                    .show()
            }
        }
    }

    private fun export(payload: String, report: Boolean = false) {
        if (pending != null) return
        pendingReport = report
        pending = payload
        val save = Intent("android.intent.action.CREATE_DOCUMENT").apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "application/json"
            putExtra(Intent.EXTRA_TITLE, if (report) "RetrofitDelta-device-check.json"
                else "inspection-"+FieldNote.decode(payload).date+".json")
        }
        runCatching { startActivityForResult(save, 71) }
            .onFailure { pending = null; message("No document picker available.") }
    }
    private fun showHistory() {
        val entries = history.all.entries.sortedByDescending { it.key }
        if(entries.isEmpty()) { message("Save a visit first."); return }
        // Preserve unreadable records and keep each visible row tied to its original key.
        val rows = entries.mapNotNull { entry ->
            runCatching {
                val visit = FieldNote.decode(entry.value.toString())
                entry.key to visit
            }.getOrNull()
        }
        if (rows.size < entries.size)
            message("Some saved visits could not be read. They remain on this device.")
        if (rows.isEmpty()) return
        val visits = rows.map { it.second }
        val names = visits.map { it.date+"  ·  "+it.building+"  ·  "+it.category }.toTypedArray()
        AlertDialog.Builder(this).setTitle("Saved visits")
            .setItems(names) { _, i ->
                val v = visits[i]
                AlertDialog.Builder(this).setTitle(v.building)
                    .setMessage(v.date+"  ·  "+v.inspector+"\n"+v.category+"  ·  "+v.status+"\n\n"+v.note)
                    .setPositiveButton("Export") { _, _ -> export(v.encode()) }
                    .setNegativeButton("Close",null)
                    .setNeutralButton("Delete") { _, _ ->
                        AlertDialog.Builder(this).setMessage("Delete this saved visit from this device?")
                            .setNegativeButton("Cancel",null)
                            .setPositiveButton("Delete") { _, _ ->
                                history.edit().remove(rows[i].first).apply()
                                message("Visit deleted.")
                            }.show()
                    }.show()
            }.setNegativeButton("Close",null).show()
    }

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        pending = state?.getString("pending")
        pendingReport = state?.getBoolean("report") ?: false
        column = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(22),dp(36),dp(22),dp(62))
        }
        scroll = ScrollView(this).also { it.addView(column) }
        setContentView(scroll)
        label("RetrofitDelta Field Pilot", 24f)
        label("Site inspections  ·  Offline")
        action("Run device check") { runChecks() }
        action("Saved visits") { showHistory() }
        val building = field("Building name")
        val inspector = field("Inspector")
        val date = field("Visit date",LocalDate.now().toString())
        date.isFocusable = false
        date.setOnClickListener {
            val d = runCatching { LocalDate.parse(date.text.toString()) }.getOrDefault(LocalDate.now())
            DatePickerDialog(this, { _, y, m, day -> date.setText(LocalDate.of(y,m+1,day).toString()) },
                d.year, d.monthValue-1, d.dayOfMonth).show()
        }
        val category = choice("Equipment", categories)
        val status = choice("Finding", statuses)
        val note = field("Inspection notes", lines=4)
        fun withNote(call: (String) -> Unit) {
            runCatching {
                val payload = FieldNote(building.text.toString(),inspector.text.toString(),
                    date.text.toString(),category.selectedItem.toString(),
                    status.selectedItem.toString(),note.text.toString()).encode()
                call(payload)
            }.onFailure { message(it.message ?: "Check the fields.") }
        }
        action("Save visit on device",true) {
            withNote { payload ->
                // Compare validated fields across legacy formatting and key order.
                val duplicate = history.all.values.any { stored ->
                    stored is String && (stored == payload ||
                        runCatching { FieldNote.decode(stored).encode() }.getOrNull() == payload)
                }
                if (duplicate) message("This visit is already saved.")
                else {
                    val key = System.currentTimeMillis().toString() + "-" + java.util.UUID.randomUUID()
                    history.edit().putString(key,payload).apply()
                    message("Visit saved. You can export it from Saved visits.")
                }
            }
        }
        action("Export current note as JSON") { withNote { export(it) } }
        action("Clear draft") {
            AlertDialog.Builder(this).setMessage("Clear this draft? Saved visits and exported files will remain.")
                .setNegativeButton("Cancel", null)
                .setPositiveButton("Clear") { _, _ ->
                    fields.values.forEach { it.setText("") }
                    choices.values.forEach { it.setSelection(0) }
                    date.setText(LocalDate.now().toString())
                    drafts.edit().clear().apply()
                    scroll.fullScroll(View.FOCUS_UP)
                }.show()
        }
        label("Transfer the JSON file privately. Select the matching building in RetrofitDelta, then choose Record inspection and select the file.")
    }
    override fun onPause() {
        super.onPause()
        val editor = drafts.edit()
        fields.forEach { (k, v) -> editor.putString(k, v.text.toString()) }
        choices.forEach { (k, v) -> editor.putInt(k, v.selectedItemPosition) }
        editor.apply()
    }
    override fun onSaveInstanceState(out: Bundle) {
        super.onSaveInstanceState(out)
        out.putString("pending",pending)
        out.putBoolean("report",pendingReport)
    }
    override fun onActivityResult(request: Int, result: Int, data: Intent?) {
        super.onActivityResult(request, result, data)
        if (request != 71) return
        val payload = pending ?: return
        val report = pendingReport
        pending = null
        pendingReport = false
        if (result != RESULT_OK) return
        val uri = data?.data
        if (uri == null || uri.scheme != "content") {
            message("Choose a document using the system file picker.")
            return
        }
        val app = applicationContext
        FieldIO.worker.execute {
            val status = runCatching {
                // CREATE_DOCUMENT supplies a new file. Some providers accept only "w".
                val stream = try {
                    app.contentResolver.openOutputStream(uri,"wt")
                } catch (_: java.io.FileNotFoundException) {
                    app.contentResolver.openOutputStream(uri,"w")
                } catch (_: IllegalArgumentException) {
                    app.contentResolver.openOutputStream(uri,"w")
                }
                requireNotNull(stream).use { it.write(payload.toByteArray(Charsets.UTF_8)) }
                if (report) "Device report saved." else "Inspection exported."
            }.getOrElse {
                if (report) "Could not save the report. Run the check again."
                else "Export failed. Your visit or draft is still available."
            }
            android.os.Handler(app.mainLooper).post {
                Toast.makeText(app,status,Toast.LENGTH_LONG).show()
            }
        }
    }
}
