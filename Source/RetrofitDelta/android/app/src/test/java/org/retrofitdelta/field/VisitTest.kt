package org.retrofitdelta.field

import android.app.Activity
import android.content.Intent
import android.content.DialogInterface
import android.net.Uri
import android.view.View
import org.robolectric.shadows.ShadowAlertDialog
import java.io.ByteArrayOutputStream
import android.view.ViewGroup
import android.widget.Button
import android.widget.EditText
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

@RunWith(RobolectricTestRunner::class)
@Config(sdk=[26,30,33,34,35],manifest=Config.NONE)
@GraphicsMode(GraphicsMode.Mode.LEGACY)
class VisitTest {
    private fun views(v: View): List<View> = listOf(v) + if(v is ViewGroup)
        (0 until v.childCount).flatMap { views(v.getChildAt(it)) } else emptyList()
    private fun fields(a: MainActivity) = views(a.window.decorView).filterIsInstance<EditText>()
    private fun press(a: MainActivity, label: String) {
        views(a.window.decorView).filterIsInstance<Button>().first { it.text.toString()==label }.performClick()
    }
    private fun fill(a: MainActivity) {
        val list = fields(a)
        assertEquals(4,list.size)
        list[0].setText("Harbor Point")
        list[1].setText("Alex")
        list[3].setText("Checked fan B2")
    }
    @Test fun saveAndRestore(){
        val ctl=Robolectric.buildActivity(MainActivity::class.java).setup()
        val a=ctl.get()
        fill(a)
        press(a,"Save visit on device")
        press(a,"Save visit on device")
        val visits=a.getSharedPreferences("visits",0).all
        assertEquals(1,visits.size)
        assertEquals("Harbor Point",FieldNote.decode(visits.values.first().toString()).building)
        ctl.pause().stop().destroy()
        val next=Robolectric.buildActivity(MainActivity::class.java).setup()
        assertEquals("Checked fan B2",fields(next.get())[3].text.toString())
        next.pause().stop().destroy()
    }
    @Test fun exportContract(){
        val controller=Robolectric.buildActivity(MainActivity::class.java).setup()
        val a=controller.get()
        press(a,"Export current note as JSON")
        assertNull(Shadows.shadowOf(a).nextStartedActivity)
        fill(a)
        press(a,"Export current note as JSON")
        val save=Shadows.shadowOf(a).nextStartedActivity
        assertEquals("android.intent.action.CREATE_DOCUMENT",save.action)
        assertEquals("application/json",save.type)
        val dest=Uri.parse("content://test.local/inspection.json")
        val out=ByteArrayOutputStream()
        Shadows.shadowOf(a.contentResolver).registerOutputStream(dest,out)
        Shadows.shadowOf(a).receiveResult(save, Activity.RESULT_OK, Intent().setData(dest))
        idleIO()
        val note=FieldNote.decode(out.toString("UTF-8"))
        assertEquals("Harbor Point",note.building)
        assertEquals("Checked fan B2",note.note)
        assertEquals("Alex",note.inspector)
        controller.pause().stop().destroy()
    }

    @Test fun deleteAndClear(){
        val ctl=Robolectric.buildActivity(MainActivity::class.java).setup()
        val a=ctl.get()
        fill(a)
        press(a,"Save visit on device")
        press(a,"Clear draft")
        ShadowAlertDialog.getLatestAlertDialog().getButton(DialogInterface.BUTTON_POSITIVE).performClick()
        Shadows.shadowOf(android.os.Looper.getMainLooper()).idle()
        assertEquals("",fields(a)[0].text.toString())
        assertEquals(1,a.getSharedPreferences("visits",0).all.size)
        press(a,"Saved visits")
        Shadows.shadowOf(ShadowAlertDialog.getLatestAlertDialog()).clickOnItem(0)
        ShadowAlertDialog.getLatestAlertDialog().getButton(DialogInterface.BUTTON_NEUTRAL).performClick()
        Shadows.shadowOf(android.os.Looper.getMainLooper()).idle()
        ShadowAlertDialog.getLatestAlertDialog().getButton(DialogInterface.BUTTON_POSITIVE).performClick()
        Shadows.shadowOf(android.os.Looper.getMainLooper()).idle()
        assertEquals(0,a.getSharedPreferences("visits",0).all.size)
        ctl.pause().stop().destroy()
    }

    @Test fun partialHistoryStillOpens() {
        val ctl = Robolectric.buildActivity(MainActivity::class.java).setup()
        val a = ctl.get()
        val prefs = a.getSharedPreferences("visits",0)
        prefs.edit().putString("9999999999999","{bad record").commit()
        fill(a)
        press(a,"Save visit on device")
        press(a,"Saved visits")
        Shadows.shadowOf(ShadowAlertDialog.getLatestAlertDialog()).clickOnItem(0)
        assertEquals("Harbor Point",Shadows.shadowOf(ShadowAlertDialog.getLatestAlertDialog()).title.toString())
        ShadowAlertDialog.getLatestAlertDialog().getButton(DialogInterface.BUTTON_NEUTRAL).performClick()
        Shadows.shadowOf(android.os.Looper.getMainLooper()).idle()
        ShadowAlertDialog.getLatestAlertDialog().getButton(DialogInterface.BUTTON_POSITIVE).performClick()
        Shadows.shadowOf(android.os.Looper.getMainLooper()).idle()
        assertEquals(setOf("9999999999999"),prefs.all.keys)
        ctl.pause().stop().destroy()
    }

    @Test fun retryExportAfterCancellation() {
        val ctl = Robolectric.buildActivity(MainActivity::class.java).setup()
        val a = ctl.get()
        fill(a)
        press(a,"Export current note as JSON")
        val first = Shadows.shadowOf(a).nextStartedActivity
        Shadows.shadowOf(a).receiveResult(first,Activity.RESULT_CANCELED,null)
        fields(a)[3].setText("ঢাকা · checked B2")
        press(a,"Export current note as JSON")
        val second = Shadows.shadowOf(a).nextStartedActivity
        val uri = Uri.parse("content://test.local/retry.json")
        val out = ByteArrayOutputStream()
        Shadows.shadowOf(a.contentResolver).registerOutputStream(uri,out)
        Shadows.shadowOf(a).receiveResult(second,Activity.RESULT_OK,Intent().setData(uri))
        idleIO()
        assertEquals("ঢাকা · checked B2", FieldNote.decode(out.toString("UTF-8")).note)
        ctl.pause().stop().destroy()
    }

    @Test fun damagedDraftTypesDoNotPreventLaunch() {
        val app = org.robolectric.RuntimeEnvironment.getApplication()
        app.getSharedPreferences("draft",0).edit().putInt("Building name", 22)
            .putString("Inspector","QA").putString("Equipment","bad-index")
            .putString("Visit date","not a date").commit()
        val ctl = Robolectric.buildActivity(MainActivity::class.java).setup()
        val view = fields(ctl.get())
        assertEquals("",view[0].text.toString())
        assertEquals("QA",view[1].text.toString())
        assertEquals(java.time.LocalDate.now().toString(),view[2].text.toString())
        ctl.pause().stop().destroy()
    }

    @Test fun rejectNonTextJson() {
        val note = FieldNote("Site","QA","2024-02-29","HVAC","Observed","Okay")
        for (bad in listOf(123, true, org.json.JSONObject.NULL)) {
            val data=org.json.JSONObject(note.encode()).put("note",bad)
            assertTrue(runCatching { FieldNote.decode(data.toString()) }.isFailure)
        }
    }

    @Test fun rejectOutOfRangeStoredDate() {
        val note = FieldNote("Site","QA","2024-02-29","HVAC","Observed","Okay")
        val bad = note.encode().replace("2024-02-29","2025-02-29")
        assertTrue(runCatching { FieldNote.decode(bad) }.isFailure)
    }

    @Test fun savedExportUsesSavedValues() {
        val ctl=Robolectric.buildActivity(MainActivity::class.java).setup()
        val a=ctl.get()
        fill(a)
        press(a,"Save visit on device")
        fields(a)[3].setText("Unsaved change")
        press(a,"Saved visits")
        Shadows.shadowOf(ShadowAlertDialog.getLatestAlertDialog()).clickOnItem(0)
        ShadowAlertDialog.getLatestAlertDialog().getButton(DialogInterface.BUTTON_POSITIVE).performClick()
        Shadows.shadowOf(android.os.Looper.getMainLooper()).idle()
        val intent = Shadows.shadowOf(a).nextStartedActivity
        val dest = Uri.parse("content://test.local/saved.json")
        val out=ByteArrayOutputStream()
        Shadows.shadowOf(a.contentResolver).registerOutputStream(dest,out)
        Shadows.shadowOf(a).receiveResult(intent,Activity.RESULT_OK,Intent().setData(dest))
        idleIO()
        assertEquals("Checked fan B2",FieldNote.decode(out.toString("UTF-8")).note)
        assertEquals("Unsaved change",fields(a)[3].text.toString())
        ctl.pause().stop().destroy()
    }

    @Test fun cancelClearLeavesDraftUntouched() {
        val ctl=Robolectric.buildActivity(MainActivity::class.java).setup()
        val a=ctl.get()
        fill(a)
        press(a,"Clear draft")
        ShadowAlertDialog.getLatestAlertDialog().getButton(DialogInterface.BUTTON_NEGATIVE).performClick()
        Shadows.shadowOf(android.os.Looper.getMainLooper()).idle()
        assertEquals("Harbor Point",fields(a)[0].text.toString())
        assertEquals("Checked fan B2",fields(a)[3].text.toString())
        ctl.pause().stop().destroy()
    }

    @Test fun duplicatePickerResultDoesNotReopenOutput() {
        val ctl=Robolectric.buildActivity(MainActivity::class.java).setup()
        val a=ctl.get()
        val dest=Uri.parse("content://test.local/stray.json")
        var opened = 0
        Shadows.shadowOf(a.contentResolver).registerOutputStreamSupplier(dest) {
            opened++
            ByteArrayOutputStream()
        }
        val method=MainActivity::class.java.getDeclaredMethod("onActivityResult",
            Int::class.javaPrimitiveType,Int::class.javaPrimitiveType,Intent::class.java)
        method.isAccessible = true
        method.invoke(a,71,Activity.RESULT_OK,Intent().setData(dest))
        assertEquals(0,opened)
        ctl.pause().stop().destroy()
    }

    private fun idleIO(){
        FieldIO.worker.submit {}.get(15, java.util.concurrent.TimeUnit.SECONDS)
        Shadows.shadowOf(android.os.Looper.getMainLooper()).idle()
    }

    @Test fun privateDeviceReport() {
        val ctl = Robolectric.buildActivity(MainActivity::class.java).setup()
        val a = ctl.get()
        fill(a)
        fields(a)[3].setText("Private record 4521")
        press(a,"Save visit on device")
        val before = a.getSharedPreferences("visits",0).all
        press(a,"Run device check")
        idleIO()
        val dialog = ShadowAlertDialog.getLatestAlertDialog()
        assertTrue(Shadows.shadowOf(dialog).title.toString().contains("6 of 6"))
        dialog.getButton(DialogInterface.BUTTON_POSITIVE).performClick()
        Shadows.shadowOf(android.os.Looper.getMainLooper()).idle()
        val save = Shadows.shadowOf(a).nextStartedActivity
        assertEquals("RetrofitDelta-device-check.json",save.getStringExtra(Intent.EXTRA_TITLE))
        val uri=Uri.parse("content://test.local/device.json")
        val bytes=ByteArrayOutputStream()
        Shadows.shadowOf(a.contentResolver).registerOutputStream(uri,bytes)
        Shadows.shadowOf(a).receiveResult(save,Activity.RESULT_OK,Intent().setData(uri))
        idleIO()
        val raw = bytes.toString("UTF-8")
        val result = org.json.JSONObject(raw)
        assertEquals(6,result.getInt("passed"))
        assertEquals(android.os.Build.VERSION.SDK_INT,result.getInt("android_api"))
        assertFalse(result.getBoolean("physical_device_confirmed"))
        assertFalse(raw.contains("Private record"))
        assertFalse(raw.contains("Alex"))
        assertEquals(before,a.getSharedPreferences("visits",0).all)
        assertTrue(a.getSharedPreferences("pilot_diagnostics",0).all.isEmpty())
        ctl.pause().stop().destroy()
    }

    @Test fun failedWriteCanBeRetried() {
        val ctl=Robolectric.buildActivity(MainActivity::class.java).setup()
        val a=ctl.get()
        fill(a)
        val uri=Uri.parse("content://test.local/full.json")
        val failed=object:java.io.OutputStream(){
            override fun write(b:Int){throw java.io.IOException("No space")}
        }
        Shadows.shadowOf(a.contentResolver).registerOutputStream(uri,failed)
        press(a,"Export current note as JSON")
        Shadows.shadowOf(a).receiveResult(Shadows.shadowOf(a).nextStartedActivity,Activity.RESULT_OK,Intent().setData(uri))
        idleIO()
        assertTrue(org.robolectric.shadows.ShadowToast.getTextOfLatestToast().contains("Export failed"))
        assertEquals("Checked fan B2",fields(a)[3].text.toString())
        val out=ByteArrayOutputStream()
        Shadows.shadowOf(a.contentResolver).registerOutputStream(uri,out)
        press(a,"Export current note as JSON")
        Shadows.shadowOf(a).receiveResult(Shadows.shadowOf(a).nextStartedActivity,Activity.RESULT_OK,Intent().setData(uri))
        idleIO()
        assertEquals("Checked fan B2",FieldNote.decode(out.toString("UTF-8")).note)
        ctl.pause().stop().destroy()
    }

    @Test fun pickerAcrossRecreation(){
        val ctl=Robolectric.buildActivity(MainActivity::class.java).setup()
        val a=ctl.get()
        fill(a)
        press(a,"Export current note as JSON")
        val state=android.os.Bundle()
        ctl.pause().saveInstanceState(state).stop().destroy()
        val resumed=Robolectric.buildActivity(MainActivity::class.java).create(state).start().resume().visible()
        val next=resumed.get()
        val dest=Uri.parse("content://test.local/restored.json")
        val out=ByteArrayOutputStream()
        Shadows.shadowOf(next.contentResolver).registerOutputStream(dest,out)
        val method=MainActivity::class.java.getDeclaredMethod("onActivityResult",
            Int::class.javaPrimitiveType,Int::class.javaPrimitiveType,Intent::class.java)
        method.isAccessible = true
        method.invoke(next,71,Activity.RESULT_OK,Intent().setData(dest))
        idleIO()
        assertEquals("Checked fan B2",FieldNote.decode(out.toString("UTF-8")).note)
        assertEquals("Harbor Point",fields(next)[0].text.toString())
        resumed.pause().stop().destroy()
    }

    @Test fun pastedVisitIsNeverSilentlyShortened() {
        val ctl = Robolectric.buildActivity(MainActivity::class.java).setup()
        val a = ctl.get()
        fill(a)
        for ((index,limit) in listOf(0 to 100, 1 to 100, 3 to 2000)) {
            val field = fields(a)[index]
            val original = field.text.toString()
            val long = "a".repeat(limit) + "ঢ"
            field.setText(long)
            assertEquals(long,field.text.toString())
            press(a,"Save visit on device")
            assertTrue(a.getSharedPreferences("visits",0).all.isEmpty())
            press(a,"Export current note as JSON")
            assertNull(Shadows.shadowOf(a).nextStartedActivity)
            field.setText(original)
        }
        fields(a)[3].setText("a".repeat(1998) + "🌍")
        press(a,"Save visit on device")
        val saved = a.getSharedPreferences("visits",0).all.values.single()
        assertEquals(fields(a)[3].text.toString(), FieldNote.decode(saved.toString()).note)
        ctl.pause().stop().destroy()
    }

    @Test fun sameVisitInCompactJsonIsNotSavedTwice() {
        val ctl = Robolectric.buildActivity(MainActivity::class.java).setup()
        val a = ctl.get()
        fill(a)
        val prefs = a.getSharedPreferences("visits",0)
        val compact = org.json.JSONObject().put("note","Checked fan B2").put("building","Harbor Point")
            .put("inspector","Alex").put("category","HVAC").put("status","Follow up")
            .put("date",fields(a)[2].text.toString()).toString()
        prefs.edit().putString("old",compact).putString("bad","{broken").commit()
        press(a,"Save visit on device")
        assertEquals(setOf("bad","old"),prefs.all.keys)
        fields(a)[3].setText("Changed finding")
        press(a,"Save visit on device")
        assertEquals(3,prefs.all.size)
        ctl.pause().stop().destroy()
    }

    @Test fun rejectTrailingBytesOrSecondVisit() {
        val sample = FieldNote("Site","QA","2024-02-29","HVAC","Observed","Okay")
        val raw = sample.encode()
        assertEquals(sample,FieldNote.decode(raw + " \n\t"))
        for (suffix in listOf(" broken",raw,"\u0000more")) {
            assertTrue(runCatching { FieldNote.decode(raw + suffix) }.isFailure)
        }
    }

    @Test fun rejectUnpairedSurrogateInsteadOfReplacingText() {
        val sample = FieldNote("Site","QA","2024-02-29","HVAC","Observed","Fan \uD800")
        assertTrue(runCatching { sample.encode() }.isFailure)
        assertTrue(runCatching { sample.copy(note="OK",inspector="Name\uDC00").encode() }.isFailure)
    }
}
