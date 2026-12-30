package org.retrofitdelta.field

import android.content.Context
import android.os.Build
import org.json.JSONObject
import java.io.File
import java.security.MessageDigest
import java.time.Instant
import java.util.concurrent.Executors

// Serialize access to check files and document providers. No field data enters the report.
object FieldIO {
    val worker = Executors.newSingleThreadExecutor { job ->
        Thread(job,"field-documents").apply { isDaemon = true }
    }
}

object DeviceCheck {
    private fun sha256(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { stream ->
            val buf = ByteArray(16384)
            while (true) {
                val n = stream.read(buf)
                if (n < 0) break
                digest.update(buf,0,n)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
    }

    fun run(context: Context): JSONObject {
        val checks = JSONObject()
        fun verify(name: String, check: () -> Boolean) {
            checks.put(name, if (runCatching(check).getOrDefault(false)) "PASS" else "FAIL")
        }
        val sample = FieldNote("Harbor Point","QA","2024-02-29","HVAC","Observed","ঢাকা · fan B2\nOK")
        verify("unicode_json") { FieldNote.decode(sample.encode()) == sample }
        verify("calendar_validation") {
            runCatching { sample.copy(date="2025-02-29").encode() }.isFailure
        }
        verify("text_validation") {
            runCatching { FieldNote.decode(JSONObject(sample.encode()).put("note",42).toString()) }.isFailure
        }
        verify("length_limits") {
            sample.copy(note="a".repeat(2000)).encode().isNotEmpty() &&
                runCatching { sample.copy(note="a".repeat(2001)).encode() }.isFailure
        }
        verify("private_preferences") {
            val prefs = context.getSharedPreferences("pilot_diagnostics",0)
            val id = java.util.UUID.randomUUID().toString()
            val ok = try {
                prefs.edit().putString(id,sample.encode()).commit() &&
                    FieldNote.decode(requireNotNull(prefs.getString(id,null))) == sample
            } finally {
                check(prefs.edit().remove(id).commit())
            }
            ok && !prefs.contains(id)
        }
        verify("private_file") {
            val file = File.createTempFile("field-check-", ".json", context.cacheDir)
            try {
                file.writeText(sample.encode(), Charsets.UTF_8)
                FieldNote.decode(file.readText(Charsets.UTF_8)) == sample
            } finally {
                check(file.delete())
            }
        }
        val fingerprint = runCatching { sha256(File(context.applicationInfo.sourceDir)) }.getOrNull()
        val failed = checks.keys().asSequence().count { checks.getString(it) != "PASS" }
        return JSONObject().put("schema","retrofitdelta.pilot.check.v1")
            .put("package",context.packageName).put("version","1.1.3")
            .put("android_api",Build.VERSION.SDK_INT).put("utc",Instant.now().toString())
            .put("base_apk_sha256",fingerprint ?: "unavailable")
            .put("checks",checks).put("passed",checks.length()-failed)
            .put("total",checks.length()).put("physical_device_confirmed",false)
            .put("scope","Synthetic local checks only. Verify phone type and visit workflow manually.")
    }
}
