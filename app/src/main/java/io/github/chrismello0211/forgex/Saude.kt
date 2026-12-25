package io.github.chrismello0211.forgex

import android.content.Context
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.util.Log
import androidx.health.connect.client.HealthConnectClient
import androidx.health.connect.client.permission.HealthPermission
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
import androidx.health.connect.client.units.Mass
import androidx.health.connect.client.units.Percentage
import java.time.Duration
import java.time.Instant
import java.time.ZoneId
import kotlin.reflect.KClass
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import kotlinx.coroutines.withTimeout
import org.json.JSONArray
import org.json.JSONObject

/**
 * Saude do Android (Health Connect). So mexe no que a pessoa liberou na tela do proprio Android:
 *
 * - grava: treinos terminados, peso e gordura corporal registrados no ForgeX
 * - le: peso e gordura de outros apps (balanca) e, no horario de um treino, batimentos e calorias (relogio)
 *
 * Quem decide o que mandar e' o site. Aqui cada registro leva o numero que ele tem no ForgeX: mandar de novo atualiza,
 * nunca duplica.
 */
internal object Saude {
    private const val TAG = "ForgeXSaude"
    private val escopo = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val principal = Handler(Looper.getMainLooper())

    private val grava by lazy { mapOf(
        "t" to HealthPermission.getWritePermission(ExerciseSessionRecord::class),
        "p" to HealthPermission.getWritePermission(WeightRecord::class),
        "g" to HealthPermission.getWritePermission(BodyFatRecord::class)) }
    private val le by lazy { mapOf(
        "lp" to HealthPermission.getReadPermission(WeightRecord::class),
        "lg" to HealthPermission.getReadPermission(BodyFatRecord::class),
        "fc" to HealthPermission.getReadPermission(HeartRateRecord::class),
        "ka" to HealthPermission.getReadPermission(ActiveCaloriesBurnedRecord::class),
        "kt" to HealthPermission.getReadPermission(TotalCaloriesBurnedRecord::class)) }

    /** Tudo o que o app pede. A pessoa escolhe item por item na tela do Android. */
    val pedidos: Set<String> get() = (grava.values + le.values).toSet()

    /** ok; instalar = Android 13 ou menos sem o app da Saude; sem = este aparelho nao tem. */
    fun estado(ctx: Context): String {
        if (Build.VERSION.SDK_INT < 28) return "sem"
        return try {
            when (HealthConnectClient.getSdkStatus(ctx)) {
                HealthConnectClient.SDK_AVAILABLE -> "ok"
                HealthConnectClient.SDK_UNAVAILABLE_PROVIDER_UPDATE_REQUIRED -> "instalar"
                else -> "sem"
            }
        } catch (e: RuntimeException) { Log.w(TAG, "estado", e); "sem" }
    }

    /** Conta pro site o que esta liberado agora. "resposta": acabou de voltar da tela de permissao. */
    fun conta(ctx: Context, resposta: Boolean = false) {
        val st = estado(ctx)
        if (st != "ok") { responde(JSONObject().put("t", "saude").put("st", st)); return }
        faz("saude", JSONObject()) {
            val tem = cliente(ctx).permissionController.getGrantedPermissions()
            val p = JSONObject()
            (grava + le).forEach { (k, v) -> p.put(k, v in tem) }
            JSONObject().put("t", "saude").put("st", "ok").put("p", p).put("resposta", resposta)
        }
    }

    fun doSite(ctx: Context, j: JSONObject) {
        val t = j.optString("t")
        if (t == "saude?") { conta(ctx); return }
        if (estado(ctx) != "ok") { responde(volta(t, j).put("erro", "sem")); return }
        faz(t, j) {
            when (t) {
                "saude-g" -> gravar(cliente(ctx), j)
                "saude-m" -> medidas(cliente(ctx), ctx.packageName, j)
                "saude-t" -> doTreino(cliente(ctx), j)
                "saude-sai" -> { cliente(ctx).permissionController.revokeAllPermissions(); volta(t, j) }
                else -> volta(t, j).put("erro", "tipo")
            }
        }
    }

    private fun cliente(ctx: Context) = HealthConnectClient.getOrCreate(ctx.applicationContext)

    private fun volta(t: String, j: JSONObject) = JSONObject().put("t", t).put("id", j.optLong("id"))

    private fun responde(r: JSONObject) { principal.post { Ponte.envia(r) } }

    private fun faz(t: String, j: JSONObject, oque: suspend () -> JSONObject) {
        escopo.launch {
            val r = try { withTimeout(20_000) { oque() } }
            catch (e: SecurityException) { Log.w(TAG, "$t sem permissao: ${e.message}"); volta(t, j).put("erro", "perm") }
            catch (e: Exception) { Log.w(TAG, "$t falhou", e); volta(t, j).put("erro", "falhou") }
            responde(r)
        }
    }

    // ---------------------------------------------------------------- do ForgeX pra Saude

    private fun registro(o: JSONObject): Record? {
        val id = o.optString("id"); if (id.isEmpty()) return null
        val aqui = Device(type = Device.TYPE_PHONE, manufacturer = Build.MANUFACTURER, model = Build.MODEL)
        val fuso = { i: Instant -> ZoneId.systemDefault().rules.getOffset(i) }
        val v = o.optLong("v")
        return when (o.optString("k")) {
            "t" -> {
                val ini = Instant.ofEpochMilli(o.getLong("ini")); val fim = Instant.ofEpochMilli(o.getLong("fim"))
                ExerciseSessionRecord(
                    startTime = ini, startZoneOffset = fuso(ini), endTime = fim, endZoneOffset = fuso(fim),
                    metadata = Metadata.activelyRecorded(clientRecordId = "t-$id", clientRecordVersion = v, device = aqui),
                    exerciseType = ExerciseSessionRecord.EXERCISE_TYPE_STRENGTH_TRAINING,
                    title = o.optString("tit").ifEmpty { null }, notes = o.optString("nota").ifEmpty { null })
            }
            "p" -> Instant.ofEpochMilli(o.getLong("em")).let { em ->
                WeightRecord(time = em, zoneOffset = fuso(em), weight = Mass.kilograms(o.getDouble("n")),
                    metadata = Metadata.manualEntry(clientRecordId = "p-$id", clientRecordVersion = v)) }
            "g" -> Instant.ofEpochMilli(o.getLong("em")).let { em ->
                BodyFatRecord(time = em, zoneOffset = fuso(em), percentage = Percentage(o.getDouble("n")),
                    metadata = Metadata.manualEntry(clientRecordId = "g-$id", clientRecordVersion = v)) }
            else -> null
        }
    }

    private val tipos: Map<String, KClass<out Record>> by lazy { mapOf("t" to ExerciseSessionRecord::class, "p" to WeightRecord::class, "g" to BodyFatRecord::class) }

    private fun lista(a: JSONArray?): List<JSONObject> = if (a == null) emptyList() else (0 until a.length()).mapNotNull { a.optJSONObject(it) }

    /** {lote:[{k,id,v,...}], apaga:[{k,id}]} -> {ok:["k:id"], ruim:["k:id"]}: "ruim" e' o que a Saude recusou de vez. */
    private suspend fun gravar(c: HealthConnectClient, j: JSONObject): JSONObject {
        val ok = JSONArray(); val ruim = JSONArray()
        val prontos = lista(j.optJSONArray("lote")).mapNotNull { o ->
            val nome = o.optString("k") + ":" + o.optString("id")
            val r = try { registro(o) } catch (e: Exception) { Log.w(TAG, "registro torto $nome: ${e.message}"); null }
            if (r == null) { ruim.put(nome); null } else nome to r
        }
        if (prontos.isNotEmpty()) try {
            c.insertRecords(prontos.map { it.second })
            prontos.forEach { ok.put(it.first) }
        } catch (e: IllegalArgumentException) {
            // um registro invalido derruba o lote inteiro: vai um por um, e so ele fica de fora
            prontos.forEach { (nome, r) ->
                try { c.insertRecords(listOf(r)); ok.put(nome) } catch (e: IllegalArgumentException) { Log.w(TAG, "recusado $nome: ${e.message}"); ruim.put(nome) }
            }
        }
        lista(j.optJSONArray("apaga")).groupBy { it.optString("k") }.forEach { (k, os) ->
            val tipo = tipos[k] ?: return@forEach
            try { c.deleteRecords(tipo, emptyList(), os.map { k + "-" + it.optString("id") }) }
            catch (e: IllegalArgumentException) { Log.w(TAG, "ja nao estava la: ${e.message}") }
            os.forEach { ok.put(k + ":" + it.optString("id")) }
        }
        Log.i(TAG, "gravou ${ok.length()}, recusados ${ruim.length()}")
        return volta("saude-g", j).put("ok", ok).put("ruim", ruim)
    }

    // ---------------------------------------------------------------- da Saude pro ForgeX

    private suspend fun <T : Record> todos(c: HealthConnectClient, tipo: KClass<T>, desde: Long, meu: String): List<T> =
        c.readRecords(ReadRecordsRequest(recordType = tipo, timeRangeFilter = TimeRangeFilter.after(Instant.ofEpochMilli(desde)), pageSize = 500))
            .records.filter { it.metadata.dataOrigin.packageName != meu }

    /** Peso e gordura que outros apps gravaram: [[quando, valor, app], ...]. */
    private suspend fun medidas(c: HealthConnectClient, meu: String, j: JSONObject): JSONObject {
        val tem = c.permissionController.getGrantedPermissions(); val desde = j.getLong("desde")
        val r = volta("saude-m", j)
        if (le["lp"] in tem) r.put("p", JSONArray(todos(c, WeightRecord::class, desde, meu)
            .map { JSONArray().put(it.time.toEpochMilli()).put(it.weight.inKilograms).put(it.metadata.dataOrigin.packageName) }))
        if (le["lg"] in tem) r.put("g", JSONArray(todos(c, BodyFatRecord::class, desde, meu)
            .map { JSONArray().put(it.time.toEpochMilli()).put(it.percentage.value).put(it.metadata.dataOrigin.packageName) }))
        return r
    }

    internal class Gasto(val ini: Instant, val fim: Instant, val kcal: Double, val app: String)

    /**
     * Calorias que caem no horario do treino, na proporcao do tempo. Um app so: o mesmo que mediu os batimentos, se tiver,
     * ou o que gravou mais. Registros do mesmo app um por cima do outro (o treino e a hora cheia) nao somam duas vezes:
     * cada minuto conta pelo registro mais curto.
     */
    internal fun kcal(gs: List<Gasto>, ini: Instant, fim: Instant, preferidos: Set<String>): Pair<Long, String>? {
        val porApp = gs.groupBy { it.app }.mapValues { (_, l) ->
            var livres = listOf(ini.toEpochMilli() to fim.toEpochMilli()); var soma = 0.0
            // registro de dia inteiro nao diz nada do treino
            l.filter { it.fim.isAfter(it.ini) && Duration.between(it.ini, it.fim).toHours() <= 6 }.sortedBy { it.fim.toEpochMilli() - it.ini.toEpochMilli() }.forEach { g ->
                val a = g.ini.toEpochMilli(); val b = g.fim.toEpochMilli(); val sobra = mutableListOf<Pair<Long, Long>>()
                livres.forEach { (x, y) ->
                    val de = maxOf(a, x); val ate = minOf(b, y)
                    if (ate <= de) sobra += x to y
                    else {
                        soma += g.kcal * (ate - de) / (b - a)
                        if (de > x) sobra += x to de
                        if (y > ate) sobra += ate to y
                    }
                }
                livres = sobra
            }
            Math.round(soma)
        }.filter { it.value >= 1 }
        val app = porApp.keys.firstOrNull { it in preferidos } ?: porApp.maxByOrNull { it.value }?.key ?: return null
        return porApp.getValue(app) to app
    }

    /**
     * Registros que podem tocar o horario do treino, direto da fonte. As somas prontas do Android nao servem: ignoram app fora
     * da lista de prioridade, inventam gasto de corpo parado quando nao ha registro, e as versoes antigas juntam os batimentos
     * num ponto so. Comeca 3 h antes pra pegar o relogio que foi ligado mais cedo.
     */
    private suspend fun <T : Record> perto(c: HealthConnectClient, tipo: KClass<T>, ini: Instant, fim: Instant): List<T> {
        val hora = TimeRangeFilter.between(ini.minus(Duration.ofHours(3)), fim); val tudo = mutableListOf<T>(); var pagina: String? = null
        for (i in 1..20) {
            val r = c.readRecords(ReadRecordsRequest(recordType = tipo, timeRangeFilter = hora, pageSize = 1000, pageToken = pagina))
            tudo += r.records; pagina = r.pageToken ?: break
        }
        return tudo
    }

    /** Batimentos e calorias no horario de um treino. */
    private suspend fun doTreino(c: HealthConnectClient, j: JSONObject): JSONObject {
        val tem = c.permissionController.getGrantedPermissions()
        val ini = Instant.ofEpochMilli(j.getLong("ini")); val fim = Instant.ofEpochMilli(j.getLong("fim"))
        val de = linkedSetOf<String>()
        val r = volta("saude-t", j)
        if (le["fc"] in tem) {
            val a = ini.toEpochMilli(); val b = fim.toEpochMilli(); val porApp = HashMap<String, MutableList<LongArray>>()
            perto(c, HeartRateRecord::class, ini, fim).forEach { reg -> reg.samples.forEach { s ->
                val t = s.time.toEpochMilli()
                if (t in a..b && s.beatsPerMinute in 25..250) porApp.getOrPut(reg.metadata.dataOrigin.packageName) { mutableListOf() } += longArrayOf(t, s.beatsPerMinute)
            } }
            // dois apps com o mesmo relogio: fica o que tem mais leituras
            porApp.maxByOrNull { it.value.size }?.let { (app, l) ->
                de += app
                val media = { x: List<LongArray> -> Math.round(x.sumOf { it[1] }.toDouble() / x.size) }
                val passo = maxOf(30_000L, (b - a) / 40); val pts = JSONArray()          // ate 40 pontos pro grafico
                l.groupBy { (it[0] - a) / passo }.toSortedMap().forEach { (q, x) -> pts.put(JSONArray().put(q * passo / 1000).put(media(x))) }
                r.put("fc", JSONObject().put("n", l.size).put("med", media(l)).put("max", l.maxOf { it[1] }).put("min", l.minOf { it[1] }).put("pts", pts))
            }
        }
        if (le["ka"] in tem) kcal(perto(c, ActiveCaloriesBurnedRecord::class, ini, fim)
            .map { Gasto(it.startTime, it.endTime, it.energy.inKilocalories, it.metadata.dataOrigin.packageName) }, ini, fim, de)?.let { (k, app) -> r.put("ka", k); de += app }
        if (le["kt"] in tem) kcal(perto(c, TotalCaloriesBurnedRecord::class, ini, fim)
            .map { Gasto(it.startTime, it.endTime, it.energy.inKilocalories, it.metadata.dataOrigin.packageName) }, ini, fim, de)?.let { (k, app) -> r.put("kt", k); de += app }
        return r.put("de", JSONArray(de))
    }
}
