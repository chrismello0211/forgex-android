package io.github.chrismello0211.forgex

import android.app.Activity
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.util.Base64
import android.util.Log
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.ScrollView
import org.json.JSONObject

/** Faz de conta que o site mandou uma mensagem (json em base64), pra testar o app em Android sem Chrome novo. */
class TesteReceiver : BroadcastReceiver() {
    override fun onReceive(ctx: Context, i: Intent) {
        val j = JSONObject(String(Base64.decode(i.getStringExtra("j"), Base64.DEFAULT)))
        when (j.optString("t")) {
            "desc" -> Log.i("ForgeXTeste", "resposta ${Descanso.doSite(ctx, j)}")
            "desc-x" -> Descanso.cancela(ctx)
            "desc?" -> Log.i("ForgeXTeste", "estado ${Descanso.estado(ctx)}")
            "widget" -> SemanaWidget.guarda(ctx, j)
            "semana" -> {
                val s = SemanaWidget.semana(ctx, java.util.Calendar.getInstance().apply { timeInMillis = j.getLong("ms") })
                Log.i("ForgeXTeste", "semana " + JSONObject().put("dias", org.json.JSONArray(s.dias)).put("hoje", s.hoje).put("feitos", s.feitos).put("seq", s.seq))
            }
        }
    }
}

/** Mostra o widget nos tamanhos e temas que existem, lado a lado, pra foto. */
class QuadroActivity : Activity() {
    override fun onCreate(b: Bundle?) {
        super.onCreate(b)
        val dp = resources.displayMetrics.density
        val col = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(Color.rgb(74, 90, 120)); setPadding(0, (60 * dp).toInt(), 0, 0) }
        fun poe(l: Int, a: Int, faz: (SemanaWidget.Companion.Semana) -> android.widget.RemoteViews, claro: Boolean) {
            val g = getSharedPreferences("widget", MODE_PRIVATE)
            val antes = g.getString("w", null)
            if (antes != null) g.edit().putString("w", JSONObject(antes).put("tema", if (claro) "claro" else "escuro").toString()).commit()
            val caixa = FrameLayout(this)
            caixa.addView(faz(SemanaWidget.semana(this)).apply(applicationContext, caixa), FrameLayout.LayoutParams((l * dp).toInt(), (a * dp).toInt()))
            col.addView(caixa, LinearLayout.LayoutParams(-2, -2).apply { setMargins((14 * dp).toInt(), (10 * dp).toInt(), 0, 0) })
            if (antes != null) g.edit().putString("w", antes).commit()
        }
        for (claro in listOf(false, true)) {
            poe(364, 210, { s -> SemanaWidget.largo(this, s, true).also { if (android.os.Build.VERSION.SDK_INT >= 31) SemanaWidget.folga(it) } }, claro)
            poe(330, 166, { SemanaWidget.largo(this, it, true) }, claro)
            poe(330, 100, { SemanaWidget.largo(this, it, false) }, claro)
            poe(150, 150, { SemanaWidget.pequeno(this, it) }, claro)
        }
        setContentView(ScrollView(this).apply { addView(col) })
    }
}
