package io.github.chrismello0211.testador

import android.app.Activity
import android.os.Bundle
import android.util.Base64
import android.util.Log
import androidx.health.connect.client.HealthConnectClient
import androidx.health.connect.client.records.ActiveCaloriesBurnedRecord
import androidx.health.connect.client.records.BodyFatRecord
import androidx.health.connect.client.records.ExerciseSessionRecord
import androidx.health.connect.client.records.HeartRateRecord
import androidx.health.connect.client.records.Record
import androidx.health.connect.client.records.TotalCaloriesBurnedRecord
import androidx.health.connect.client.records.WeightRecord
import androidx.health.connect.client.records.metadata.Device
import androidx.health.connect.client.records.metadata.Metadata
import androidx.health.connect.client.request.ReadRecordsRequest
import androidx.health.connect.client.time.TimeRangeFilter
import androidx.health.connect.client.units.Energy
import androidx.health.connect.client.units.Mass
import androidx.health.connect.client.units.Percentage
import java.time.Instant
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject

/** Abre, faz o que veio em "j" (json em base64) e fecha. Tela, e nao servico, porque a Saude so deixa ler com o app na frente. */
class TelaActivity : Activity() {
    override fun onCreate(b: Bundle?) {
        super.onCreate(b)
        val j = JSONObject(String(Base64.decode(intent.getStringExtra("j") ?: "e30=", Base64.DEFAULT)))
        CoroutineScope(Dispatchers.Main).launch {
            val r = try { faz(HealthConnectClient.getOrCreate(this@TelaActivity), j) } catch (e: Exception) { "erro $e" }
            Log.i("Testador", j.optString("faz") + " " + r)
            finish()
        }
    }

    private suspend fun faz(c: HealthConnectClient, j: JSONObject): String {
        fun i(k: String) = Instant.ofEpochMilli(j.getLong(k))
        when (j.optString("faz")) {
            "peso" -> c.insertRecords(listOf<Record>(
                WeightRecord(i("em"), null, Mass.kilograms(j.getDouble("kg")), Metadata.autoRecorded(Device(type = Device.TYPE_SCALE))),
                BodyFatRecord(i("em"), null, Percentage(j.getDouble("pct")), Metadata.autoRecorded(Device(type = Device.TYPE_SCALE)))))
            "treino" -> {
                val ini = i("ini"); val fim = i("fim"); val rel = Device(type = Device.TYPE_WATCH)
                val am = mutableListOf<HeartRateRecord.Sample>(); var q = ini; var n = 0
                while (q.isBefore(fim)) { am += HeartRateRecord.Sample(q, 100L + (n * 7) % 60); q = q.plusSeconds(20); n++ }
                c.insertRecords(listOf<Record>(
                    HeartRateRecord(ini, null, fim, null, am, Metadata.autoRecorded(rel)),
                    ActiveCaloriesBurnedRecord(ini, null, fim, null, Energy.kilocalories(j.getDouble("ka")), Metadata.autoRecorded(rel)),
                    TotalCaloriesBurnedRecord(ini, null, fim, null, Energy.kilocalories(j.getDouble("kt")), Metadata.autoRecorded(rel))))
            }
            "hora" -> c.insertRecords(listOf<Record>(ActiveCaloriesBurnedRecord(i("ini"), null, i("fim"), null, Energy.kilocalories(j.getDouble("ka")), Metadata.autoRecorded(Device(type = Device.TYPE_WATCH)))))
            "le" -> {
                val f = TimeRangeFilter.after(i("desde")); val r = JSONObject()
                r.put("treinos", JSONArray(c.readRecords(ReadRecordsRequest(ExerciseSessionRecord::class, f)).records.map {
                    JSONObject().put("de", it.metadata.dataOrigin.packageName).put("tipo", it.exerciseType).put("tit", it.title).put("nota", it.notes)
                        .put("ini", it.startTime.toEpochMilli()).put("fim", it.endTime.toEpochMilli()) }))
                r.put("pesos", JSONArray(c.readRecords(ReadRecordsRequest(WeightRecord::class, f)).records.map {
                    JSONArray().put(it.metadata.dataOrigin.packageName).put(it.weight.inKilograms) }))
                r.put("gord", JSONArray(c.readRecords(ReadRecordsRequest(BodyFatRecord::class, f)).records.map {
                    JSONArray().put(it.metadata.dataOrigin.packageName).put(it.percentage.value) }))
                return r.toString()
            }
        }
        return "ok"
    }
}
