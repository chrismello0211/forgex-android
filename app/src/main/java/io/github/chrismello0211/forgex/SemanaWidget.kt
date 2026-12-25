package io.github.chrismello0211.forgex

import android.app.AlarmManager
import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.util.SizeF
import android.util.TypedValue
import android.view.View
import android.widget.RemoteViews
import androidx.annotation.RequiresApi
import org.json.JSONException
import org.json.JSONObject
import java.text.SimpleDateFormat
import java.util.Calendar
import java.util.Locale

/**
 * Widget da tela inicial: os dias treinados na semana, a sequencia e o proximo treino.
 *
 * Os numeros vem do site (que ja sabe a meta, a sequencia e a ordem das fichas) e ficam guardados aqui. A virada da
 * semana e o "hoje" sao recalculados pelo proprio widget, entao ele nao envelhece se a pessoa ficar dias sem abrir.
 */
class SemanaWidget : AppWidgetProvider() {

    override fun onUpdate(ctx: Context, m: AppWidgetManager, ids: IntArray) {
        ids.forEach { desenha(ctx, m, it) }
        agendaVirada(ctx)
    }

    override fun onAppWidgetOptionsChanged(ctx: Context, m: AppWidgetManager, id: Int, o: Bundle?) = desenha(ctx, m, id)

    override fun onEnabled(ctx: Context) = Ponte.seMudou()

    override fun onDisabled(ctx: Context) = Ponte.seMudou()

    override fun onReceive(ctx: Context, i: Intent) {
        super.onReceive(ctx, i)
        if (i.action == A_VIRA) atualiza(ctx)
    }

    internal companion object {
        private const val A_VIRA = "forgex.widget.VIRA"
        private const val SITE = "https://chrismello0211.github.io/treino-gym/"
        private val CASAS = intArrayOf(R.id.d0, R.id.d1, R.id.d2, R.id.d3, R.id.d4, R.id.d5, R.id.d6)
        private val LETRAS = intArrayOf(R.id.l0, R.id.l1, R.id.l2, R.id.l3, R.id.l4, R.id.l5, R.id.l6)

        private fun pr(ctx: Context) = ctx.getSharedPreferences("widget", Context.MODE_PRIVATE)
        private fun gestor(ctx: Context): AppWidgetManager? = AppWidgetManager.getInstance(ctx)
        private fun eu(ctx: Context) = ComponentName(ctx, SemanaWidget::class.java)

        fun quantos(ctx: Context): Int = try { gestor(ctx)?.getAppWidgetIds(eu(ctx))?.size ?: 0 } catch (_: RuntimeException) { 0 }

        fun podeFixar(ctx: Context): Boolean =
            Build.VERSION.SDK_INT >= 26 && try { gestor(ctx)?.isRequestPinAppWidgetSupported == true } catch (_: RuntimeException) { false }

        fun pedePraFixar(ctx: Context) {
            if (Build.VERSION.SDK_INT < 26) return
            try { gestor(ctx)?.requestPinAppWidget(eu(ctx), null, null) } catch (_: IllegalStateException) { }
        }

        fun guarda(ctx: Context, j: JSONObject) {
            j.remove("t")
            pr(ctx).edit().putString("w", j.toString()).apply()
            atualiza(ctx)
        }

        fun atualiza(ctx: Context) {
            val m = gestor(ctx) ?: return
            val ids = m.getAppWidgetIds(eu(ctx))
            if (ids.isEmpty()) return
            ids.forEach { desenha(ctx, m, it) }
            agendaVirada(ctx)
        }

        /** Logo depois da meia-noite o "hoje" anda (sem acordar o aparelho: vale na proxima vez que a tela ligar). */
        private fun agendaVirada(ctx: Context) {
            if (quantos(ctx) == 0) return
            val c = Calendar.getInstance()
            c.add(Calendar.DAY_OF_YEAR, 1)
            c.set(Calendar.HOUR_OF_DAY, 0); c.set(Calendar.MINUTE, 0); c.set(Calendar.SECOND, 20); c.set(Calendar.MILLISECOND, 0)
            val p = PendingIntent.getBroadcast(
                ctx, 0, Intent(A_VIRA).setComponent(eu(ctx)),
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
            )
            (ctx.getSystemService(Context.ALARM_SERVICE) as AlarmManager).set(AlarmManager.RTC, c.timeInMillis, p)
        }

        // ---------- o que mostrar ----------

        internal class Semana(
            val dias: IntArray, val hoje: Int, val feitos: Int, val meta: Int, val seq: Int,
            val proxId: String, val proxTit: String, val proxSub: String, val emTreino: Boolean, val claro: Boolean, val vazio: Boolean,
        )

        private fun dia(c: Calendar): String = SimpleDateFormat("yyyy-MM-dd", Locale.US).format(c.time)

        /** Le o que o site mandou e ajusta pra semana de hoje. */
        internal fun semana(ctx: Context, agora: Calendar = Calendar.getInstance()): Semana {
            val j = try { pr(ctx).getString("w", null)?.let { JSONObject(it) } } catch (_: JSONException) { null }
            val hoje = (agora.get(Calendar.DAY_OF_WEEK) + 5) % 7          // segunda = 0
            val seg = agora.clone() as Calendar
            seg.add(Calendar.DAY_OF_YEAR, -hoje)
            val passada = seg.clone() as Calendar
            passada.add(Calendar.DAY_OF_YEAR, -7)
            val dias = IntArray(7)
            val meta = j?.optInt("meta") ?: 0
            var feitos = 0
            var seq = 0
            if (j != null) {
                val sem = j.optString("sem")
                val n = j.optInt("n")
                if (sem == dia(seg)) {
                    j.optJSONArray("dias")?.let { a -> for (i in 0 until minOf(7, a.length())) dias[i] = a.optInt(i) }
                    feitos = n
                    seq = j.optInt("seq")
                } else if (sem == dia(passada) && meta > 0 && n >= meta) {
                    seq = j.optInt("seq")                                    // semana nova: a sequencia so continua se a anterior bateu a meta
                }
            }
            val px = j?.optJSONObject("prox")
            return Semana(
                dias, hoje, feitos, meta, seq,
                px?.optString("id").orEmpty(), px?.optString("tit").orEmpty(), px?.optString("sub").orEmpty(),
                j?.optBoolean("ativo") == true, j?.optString("tema") == "claro", j == null,
            )
        }

        // ---------- desenho ----------

        private fun desenha(ctx: Context, m: AppWidgetManager, id: Int) {
            val s = semana(ctx)
            val v = if (Build.VERSION.SDK_INT >= 31) {
                RemoteViews(mapOf(
                    SizeF(100f, 100f) to pequeno(ctx, s),
                    SizeF(230f, 90f) to largo(ctx, s, false),
                    SizeF(230f, 150f) to largo(ctx, s, true),
                    SizeF(290f, 192f) to largo(ctx, s, true).also { folga(it) },
                ))
            } else {
                val o = m.getAppWidgetOptions(id)
                val l = o.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH, 250)
                val a = o.getInt(AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT, 150)
                if (l < 230) pequeno(ctx, s) else largo(ctx, s, a >= 150)
            }
            m.updateAppWidget(id, v)
        }

        internal fun largo(ctx: Context, s: Semana, alto: Boolean): RemoteViews {
            val v = RemoteViews(ctx.packageName, if (s.claro) R.layout.widget_semana_claro else R.layout.widget_semana)
            v.setTextViewText(R.id.resumo, resumo(ctx, s))
            sequencia(ctx, v, s)
            for (i in 0..6) {
                v.setImageViewResource(CASAS[i], casa(s, i))
                v.setTextColor(LETRAS[i], if (i == s.hoje) (if (s.claro) 0xFF101114.toInt() else 0xFFFFFFFF.toInt()) else (if (s.claro) 0xFF6B7280.toInt() else 0xFF8B95A3.toInt()))
            }
            v.setContentDescription(R.id.semana, lidos(ctx, s))
            v.setViewVisibility(R.id.pe, if (alto) View.VISIBLE else View.GONE)
            if (!alto) {                                                     // uma linha so: menos respiro pros circulos caberem
                val d = ctx.resources.displayMetrics.density
                v.setViewPadding(android.R.id.background, (16 * d).toInt(), (5 * d).toInt(), (16 * d).toInt(), (5 * d).toInt())
            }
            v.setTextViewText(R.id.prox_rot, ctx.getString(if (s.emTreino) R.string.w_em_treino else R.string.w_proximo))
            v.setTextViewText(R.id.prox_tit, s.proxTit.ifEmpty { ctx.getString(if (s.vazio) R.string.w_abra else R.string.w_livre) })
            v.setTextViewText(R.id.comecar, ctx.getString(if (s.emTreino) R.string.w_continuar else if (s.vazio) R.string.w_abrir else R.string.w_comecar))
            v.setOnClickPendingIntent(android.R.id.background, abre(ctx))
            v.setOnClickPendingIntent(R.id.comecar, if (s.emTreino || s.proxId.isEmpty()) abre(ctx) else comeca(ctx, s.proxId))
            return v
        }

        /** Sobrou espaco: tudo cresce junto (Android 12+). */
        @RequiresApi(31)
        internal fun folga(v: RemoteViews) {
            for (c in CASAS) { v.setViewLayoutWidth(c, 36f, TypedValue.COMPLEX_UNIT_DIP); v.setViewLayoutHeight(c, 36f, TypedValue.COMPLEX_UNIT_DIP) }
            for (l in LETRAS) v.setTextViewTextSize(l, TypedValue.COMPLEX_UNIT_SP, 12f)
            for (t in intArrayOf(R.id.resumo, R.id.seq)) v.setTextViewTextSize(t, TypedValue.COMPLEX_UNIT_SP, 14.5f)
            v.setTextViewTextSize(R.id.prox_rot, TypedValue.COMPLEX_UNIT_SP, 12f)
            v.setTextViewTextSize(R.id.prox_tit, TypedValue.COMPLEX_UNIT_SP, 17f)
            v.setTextViewTextSize(R.id.comecar, TypedValue.COMPLEX_UNIT_SP, 15f)
            v.setViewLayoutHeight(R.id.comecar, 44f, TypedValue.COMPLEX_UNIT_DIP)
            v.setViewLayoutMargin(R.id.semana, RemoteViews.MARGIN_TOP, 16f, TypedValue.COMPLEX_UNIT_DIP)
            v.setViewLayoutMargin(R.id.pe, RemoteViews.MARGIN_TOP, 18f, TypedValue.COMPLEX_UNIT_DIP)
        }

        internal fun pequeno(ctx: Context, s: Semana): RemoteViews {
            val v = RemoteViews(ctx.packageName, if (s.claro) R.layout.widget_pequeno_claro else R.layout.widget_pequeno)
            v.setTextViewText(R.id.num, if (s.meta > 0) "${s.feitos}/${s.meta}" else "${s.feitos}")
            v.setProgressBar(R.id.anel, 100, if (s.meta > 0) minOf(100, s.feitos * 100 / s.meta) else if (s.feitos > 0) 100 else 0, false)
            v.setTextViewText(R.id.rot, ctx.resources.getQuantityString(R.plurals.w_treinos_semana, if (s.meta > 0) s.meta else s.feitos))
            sequencia(ctx, v, s)
            v.setOnClickPendingIntent(android.R.id.background, abre(ctx))
            return v
        }

        private fun sequencia(ctx: Context, v: RemoteViews, s: Semana) {
            v.setViewVisibility(R.id.seq, if (s.seq > 0) View.VISIBLE else View.GONE)
            if (s.seq > 0) v.setTextViewText(R.id.seq, "🔥 " + ctx.resources.getQuantityString(R.plurals.w_semanas, s.seq, s.seq))
        }

        private fun resumo(ctx: Context, s: Semana): String {
            val r = ctx.resources
            return when {
                s.meta <= 0 -> if (s.feitos == 0) ctx.getString(R.string.w_semana) else r.getQuantityString(R.plurals.w_na_semana, s.feitos, s.feitos)
                s.feitos >= s.meta -> ctx.getString(R.string.w_meta_ok, s.feitos, s.meta)
                else -> ctx.getString(R.string.w_meta, s.feitos, s.meta)
            }
        }

        /** Os circulos em palavras, pra quem usa leitor de tela. */
        private fun lidos(ctx: Context, s: Semana): String {
            val nomes = ctx.resources.getStringArray(R.array.w_dias)
            val feitos = (0..6).filter { s.dias[it] > 0 }.joinToString(", ") { nomes[it] }
            return if (feitos.isEmpty()) ctx.getString(R.string.w_semana) else ctx.getString(R.string.w_treinou, feitos)
        }

        private fun casa(s: Semana, i: Int): Int = when {
            s.dias[i] > 0 -> R.drawable.w_feito
            i == s.hoje -> if (s.claro) R.drawable.w_hoje_claro else R.drawable.w_hoje
            else -> if (s.claro) R.drawable.w_vazio_claro else R.drawable.w_vazio
        }

        private fun abre(ctx: Context): PendingIntent {
            val i = ctx.packageManager.getLaunchIntentForPackage(ctx.packageName) ?: Intent(ctx, LauncherActivity::class.java)
            return PendingIntent.getActivity(ctx, 0, i, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        }

        private fun comeca(ctx: Context, rid: String): PendingIntent {
            // depois do "#": com o site ja aberto o Chrome so avisa a pagina, sem recarregar
            val url = Uri.parse(SITE).buildUpon().encodedFragment("comecar=" + Uri.encode(rid)).build()
            val i = Intent(Intent.ACTION_VIEW, url, ctx, LauncherActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            return PendingIntent.getActivity(ctx, 1, i, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        }
    }
}
