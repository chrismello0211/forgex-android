package io.github.chrismello0211.forgex

import android.app.AlarmManager
import android.app.KeyguardManager
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.media.AudioAttributes
import android.net.Uri
import android.os.Build
import android.os.PowerManager
import android.os.SystemClock
import android.util.Log
import android.widget.RemoteViews
import androidx.annotation.RequiresApi
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationCompat.Metric
import androidx.core.app.NotificationManagerCompat
import org.json.JSONException
import org.json.JSONObject
import java.time.Instant

/**
 * Descanso entre as series contando na tela bloqueada.
 *
 * O site avisa quando o descanso comeca, muda ou e' cancelado; daqui sai a notificacao com a contagem e os botoes, e
 * o aviso com som no fim. Nao ha servico rodando nem permissao de alarme exato: a propria notificacao tem prazo de
 * validade (setTimeoutAfter), e quando ele vence o Android chama o deleteIntent na hora certa, mesmo com a tela
 * apagada e com este processo fechado. Nos Androids antigos (ate o 11) um alarme exato faz par com isso.
 */
internal object Descanso {
    private const val TAG = "ForgeXDescanso"
    const val RODANDO = "rodando"
    const val PULADO = "pulado"
    const val FIM = "fim"
    const val OCULTO = "oculto"          // a pessoa dispensou a notificacao antes do fim

    const val A_MENOS = "forgex.descanso.MENOS"
    const val A_MAIS = "forgex.descanso.MAIS"
    const val A_PULA = "forgex.descanso.PULA"
    const val A_ACABOU = "forgex.descanso.ACABOU"

    private const val N_CONTA = 4101
    private const val N_FIM = 4102
    private const val CANAL_CONTA = "descanso"
    private const val LARANJA = 0xFFFF5A00.toInt()
    private const val FICA_MS = 90_000L       // o aviso do fim some sozinho
    private const val FOLGA_MS = 1_500L

    private fun pr(ctx: Context) = ctx.getSharedPreferences("descanso", Context.MODE_PRIVATE)

    fun estado(ctx: Context): JSONObject? = try {
        pr(ctx).getString("e", null)?.let { JSONObject(it) }
    } catch (_: JSONException) { null }

    private fun grava(ctx: Context, e: JSONObject) = pr(ctx).edit().putString("e", e.toString()).apply()

    // ---------- pedidos do site ----------

    /** Comecou (ou mudou) um descanso. Devolve a confirmacao; ok=false manda o site usar o aviso de sempre. */
    fun doSite(ctx: Context, j: JSONObject): JSONObject? {
        val id = j.optString("id").take(60)
        val resta = j.optLong("resta")
        if (id.isEmpty() || resta <= 0 || resta > 3 * 3600_000L) return null
        val e = JSONObject()
            .put("id", id)
            .put("fim", System.currentTimeMillis() + resta)
            .put("total", j.optInt("total", (resta / 1000).toInt()))
            .put("tit", j.optString("tit").take(80).ifEmpty { ctx.getString(R.string.desc_titulo) })
            .put("sub", j.optString("sub").take(140))
            .put("av", j.optString("av").take(160))               // texto do aviso do fim
            .put("ex", j.optString("ex").take(80))                // exercicio da proxima serie
            .put("som", j.optBoolean("som", true))
            .put("vibra", j.optBoolean("vibra", true))
            .put("m", j.optJSONArray("m") ?: JSONObject.NULL)      // ate 2 pares [valor, rotulo] da proxima serie (Android 17)
            .put("x", j.optJSONObject("x") ?: JSONObject.NULL)
            .put("estado", RODANDO)
        grava(ctx, e)
        val nm = NotificationManagerCompat.from(ctx)
        nm.cancel(N_FIM)
        val ok = mostra(ctx, e)
        return JSONObject().put("t", "desc-ok").put("id", id).put("ok", ok)
    }

    /** Descanso cancelado no site (pulou, concluiu ou descartou o treino). */
    fun cancela(ctx: Context) {
        pr(ctx).edit().remove("e").apply()
        tira(ctx)
        NotificationManagerCompat.from(ctx).cancel(N_FIM)
    }

    // ---------- botoes da notificacao ----------

    fun ajusta(ctx: Context, id: String, seg: Int) {
        val e = estado(ctx) ?: return
        if (e.optString("id") != id || e.optString("estado") != RODANDO) return
        val fim = e.optLong("fim") + seg * 1000L
        if (fim - System.currentTimeMillis() < 1000) { pula(ctx, id); return }
        e.put("fim", fim).put("total", maxOf(1, e.optInt("total") + seg))
        grava(ctx, e)
        mostra(ctx, e)
        conta(e)
    }

    fun pula(ctx: Context, id: String) {
        val e = estado(ctx) ?: return
        if (e.optString("id") != id || e.optString("estado") != RODANDO) return
        e.put("estado", PULADO)
        grava(ctx, e)
        tira(ctx)
        conta(e)
    }

    /** O prazo venceu (ou a pessoa dispensou a notificacao antes). */
    fun acabou(ctx: Context, id: String) {
        val e = estado(ctx) ?: return
        if (e.optString("id") != id || e.optString("estado") != RODANDO) return
        if (System.currentTimeMillis() < e.optLong("fim") - FOLGA_MS) {
            Log.d(TAG, "dispensada antes do fim")
            e.put("estado", OCULTO)
            grava(ctx, e)
            tira(ctx)
            conta(e)
            return
        }
        e.put("estado", FIM)
        grava(ctx, e)
        tira(ctx)
        val vendo = naTela(ctx)
        Log.d(TAG, "acabou, atraso ${System.currentTimeMillis() - e.optLong("fim")} ms, app na tela=$vendo")
        if (!vendo) avisa(ctx, e)             // com o app aberto, quem toca e vibra e' o proprio site
        conta(e)
    }

    /** Conta pro site o que mudou fora dele. Se a conversa caiu, tenta refazer. */
    private fun conta(e: JSONObject) {
        if (!Ponte.envia(JSONObject().put("t", "desc").put("e", e))) Ponte.retoma()
    }

    private fun naTela(ctx: Context): Boolean {
        val ligada = (ctx.getSystemService(Context.POWER_SERVICE) as PowerManager).isInteractive
        val travada = (ctx.getSystemService(Context.KEYGUARD_SERVICE) as KeyguardManager).isKeyguardLocked
        return Ponte.naTela && ligada && !travada
    }

    // ---------- notificacoes ----------

    private fun acao(ctx: Context, acao: String, id: String): PendingIntent = PendingIntent.getBroadcast(
        ctx, 0, Intent(acao).setClass(ctx, DescansoReceiver::class.java).putExtra("id", id),
        PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
    )

    private fun abre(ctx: Context): PendingIntent? {
        // o mesmo toque do icone: traz o app do jeito que ele estava, sem recarregar
        val i = ctx.packageManager.getLaunchIntentForPackage(ctx.packageName) ?: return null
        return PendingIntent.getActivity(ctx, 0, i, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
    }

    private fun mostra(ctx: Context, e: JSONObject): Boolean {
        val nm = NotificationManagerCompat.from(ctx)
        if (!nm.areNotificationsEnabled()) return false
        canalConta(ctx)
        if (Build.VERSION.SDK_INT >= 26 &&
            nm.getNotificationChannel(CANAL_CONTA)?.importance == NotificationManager.IMPORTANCE_NONE) return false
        val id = e.optString("id")
        val fim = e.optLong("fim")
        val resta = fim - System.currentTimeMillis()
        if (resta <= 0) return false
        val acabou = acao(ctx, A_ACABOU, id)
        val b = NotificationCompat.Builder(ctx, CANAL_CONTA)
            .setSmallIcon(R.drawable.ic_x)
            .setColor(LARANJA)
            .setContentTitle(e.optString("tit"))
            .setContentText(e.optString("sub"))
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setCategory(NotificationCompat.CATEGORY_STOPWATCH)
            .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
            .setShowWhen(true).setWhen(fim).setUsesChronometer(true).setChronometerCountDown(true)
            .setContentIntent(abre(ctx))
            .setDeleteIntent(acabou)
            .setTimeoutAfter(resta)
            .addAction(0, ctx.getString(R.string.desc_menos), acao(ctx, A_MENOS, id))
            .addAction(0, ctx.getString(R.string.desc_mais), acao(ctx, A_MAIS, id))
            .addAction(0, ctx.getString(R.string.desc_pular), acao(ctx, A_PULA, id))
        if (aoVivo()) {
            b.setRequestPromotedOngoing(true)
            if (Build.VERSION.SDK_INT >= 37) {
                // a contagem ja vem grande no corpo: o titulo fica pro exercicio
                if (e.optString("ex").isNotEmpty()) b.setContentTitle(e.optString("ex"))
                b.setStyle(medidas(ctx, e, fim))
            }
        } else {
            b.setStyle(NotificationCompat.DecoratedCustomViewStyle())
                .setCustomContentView(quadro(ctx, e, resta, true))
                .setCustomBigContentView(quadro(ctx, e, resta, false))
        }
        return try {
            nm.notify(N_CONTA, b.build())
            if (Build.VERSION.SDK_INT <= 30) alarme(ctx).setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, fim, acabou)
            true
        } catch (ex: SecurityException) {
            Log.w(TAG, "sem permissao", ex); false
        }
    }

    /** Android 16 QPR em diante: "atualizacao ao vivo" (tempo na barra de status, topo da tela bloqueada). */
    private fun aoVivo() = Build.VERSION.SDK_INT >= 36 && Build.VERSION.SDK_INT_FULL >= 3_600_001

    /** Android 17+: contagem grande do proprio sistema, com a proxima serie do lado. */
    @RequiresApi(37)
    private fun medidas(ctx: Context, e: JSONObject, fim: Long): NotificationCompat.MetricStyle {
        val st = NotificationCompat.MetricStyle().addMetric(
            Metric(Metric.TimeDifference.forTimer(Instant.ofEpochMilli(fim), Metric.TimeDifference.FORMAT_CHRONOMETER), ctx.getString(R.string.desc_titulo)),
        )
        val m = e.optJSONArray("m") ?: return st
        for (i in 0 until minOf(2, m.length())) {
            val par = m.optJSONArray(i) ?: continue
            st.addMetric(Metric(Metric.FixedText(par.optString(0).take(14)), par.optString(1).take(20)))
        }
        return st
    }

    /** Contagem grande, legivel de longe. Fechada, ela ja traz +15 e Pular; aberta, os tres botoes do sistema. */
    private fun quadro(ctx: Context, e: JSONObject, resta: Long, fechada: Boolean): RemoteViews {
        val v = RemoteViews(ctx.packageName, if (fechada) R.layout.notif_descanso else R.layout.notif_descanso_aberta)
        v.setTextViewText(R.id.tit, e.optString("tit"))
        v.setTextViewText(R.id.sub, e.optString("sub"))
        v.setChronometerCountDown(R.id.relogio, true)
        v.setChronometer(R.id.relogio, SystemClock.elapsedRealtime() + resta, null, true)
        if (fechada) {
            v.setOnClickPendingIntent(R.id.mais, acao(ctx, A_MAIS, e.optString("id")))
            v.setOnClickPendingIntent(R.id.pular, acao(ctx, A_PULA, e.optString("id")))
        }
        return v
    }

    private fun avisa(ctx: Context, e: JSONObject) {
        val som = e.optBoolean("som", true)
        val vibra = e.optBoolean("vibra", true)
        val n: Notification = NotificationCompat.Builder(ctx, canalFim(ctx, som, vibra))
            .setSmallIcon(R.drawable.ic_x)
            .setColor(LARANJA)
            .setContentTitle(ctx.getString(R.string.desc_fim))
            .setContentText(e.optString("av").ifEmpty { e.optString("sub") })
            .setCategory(NotificationCompat.CATEGORY_ALARM)
            .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setSound(if (som) toque(ctx) else null)
            .setVibrate(if (vibra) PULSOS else null)
            .setAutoCancel(true)
            .setContentIntent(abre(ctx))
            .setTimeoutAfter(FICA_MS)
            .build()
        try {
            NotificationManagerCompat.from(ctx).notify(N_FIM, n)
        } catch (ex: SecurityException) {
            Log.w(TAG, "sem permissao", ex)
        }
    }

    private fun tira(ctx: Context) {
        NotificationManagerCompat.from(ctx).cancel(N_CONTA)
        if (Build.VERSION.SDK_INT <= 30) alarme(ctx).cancel(acao(ctx, A_ACABOU, ""))
    }

    private fun alarme(ctx: Context) = ctx.getSystemService(Context.ALARM_SERVICE) as AlarmManager

    // ---------- canais ----------

    private val PULSOS = longArrayOf(0, 260, 120, 260, 120, 520)

    private fun toque(ctx: Context): Uri = Uri.parse("android.resource://${ctx.packageName}/${R.raw.fim_descanso}")

    private fun canalConta(ctx: Context) {
        if (Build.VERSION.SDK_INT < 26) return
        val c = NotificationChannel(CANAL_CONTA, ctx.getString(R.string.canal_conta), NotificationManager.IMPORTANCE_DEFAULT)
        c.description = ctx.getString(R.string.canal_conta_txt)
        c.setSound(null, null)
        c.enableVibration(false)
        c.setShowBadge(false)
        c.lockscreenVisibility = Notification.VISIBILITY_PUBLIC
        NotificationManagerCompat.from(ctx).createNotificationChannel(c)
    }

    /** Som e vibracao de um canal nao mudam depois de criados: cada combinacao dos Ajustes tem o seu, criado so quando usado. */
    private fun canalFim(ctx: Context, som: Boolean, vibra: Boolean): String {
        val id = "descanso_fim" + (if (som) "_som" else "") + (if (vibra) "_vibra" else "")
        if (Build.VERSION.SDK_INT < 26) return id
        val nome = when {
            som && vibra -> R.string.canal_fim
            som -> R.string.canal_fim_som
            vibra -> R.string.canal_fim_vibra
            else -> R.string.canal_fim_quieto
        }
        val c = NotificationChannel(id, ctx.getString(nome), NotificationManager.IMPORTANCE_HIGH)
        c.description = ctx.getString(R.string.canal_fim_txt)
        if (som) c.setSound(toque(ctx), AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_NOTIFICATION_EVENT)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build())
        else c.setSound(null, null)
        c.enableVibration(vibra)
        if (vibra) c.vibrationPattern = PULSOS
        c.setShowBadge(false)
        c.lockscreenVisibility = Notification.VISIBILITY_PUBLIC
        NotificationManagerCompat.from(ctx).createNotificationChannel(c)
        return id
    }
}

class DescansoReceiver : BroadcastReceiver() {
    override fun onReceive(ctx: Context, i: Intent) {
        val id = i.getStringExtra("id") ?: return
        when (i.action) {
            Descanso.A_MENOS -> Descanso.ajusta(ctx, id, -15)
            Descanso.A_MAIS -> Descanso.ajusta(ctx, id, 15)
            Descanso.A_PULA -> Descanso.pula(ctx, id)
            Descanso.A_ACABOU -> Descanso.acabou(ctx, id)
        }
    }
}
