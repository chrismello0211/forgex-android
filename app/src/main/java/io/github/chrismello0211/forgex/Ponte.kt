package io.github.chrismello0211.forgex

import android.content.ComponentName
import android.content.Context
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.util.Log
import androidx.browser.customtabs.CustomTabsCallback
import androidx.browser.customtabs.CustomTabsClient
import androidx.browser.customtabs.CustomTabsService
import androidx.browser.customtabs.CustomTabsServiceConnection
import androidx.browser.customtabs.CustomTabsSession
import androidx.core.app.NotificationManagerCompat
import org.json.JSONException
import org.json.JSONObject

/**
 * Conversa entre o site (aberto no Chrome) e o app.
 *
 * So existe com o endereco verificado: o Chrome confere no assetlinks.json do site que este app pode falar em nome
 * dele ("use_as_origin") antes de abrir o canal. Mensagens em JSON, campo "t" = tipo. Sem canal, nada quebra: o
 * site percebe que ninguem respondeu e continua como sempre.
 */
internal object Ponte {
    private const val TAG = "ForgeXPonte"
    private const val VERSAO = 1
    private val ORIGEM: Uri = Uri.parse("https://chrismello0211.github.io")

    private lateinit var app: Context
    private var cliente: CustomTabsClient? = null
    private var sessao: CustomTabsSession? = null
    private var ligando = false
    private var carregada = false

    /** O canal com a pagina esta aberto. */
    var pronta = false
        private set

    /** A pagina esta na tela (o Chrome avisa quando some e volta; a pagina tambem). */
    var naTela = false
        private set

    fun prepara(ctx: Context) {
        app = ctx.applicationContext
    }

    private fun pr() = app.getSharedPreferences("ponte", Context.MODE_PRIVATE)

    /** Pacote do navegador que abriu o site. */
    fun navegador(): String? = pr().getString("provedor", null)

    val callback = object : CustomTabsCallback() {
        override fun onNavigationEvent(navigationEvent: Int, extras: Bundle?) {
            when (navigationEvent) {
                // So com a pagina pronta: antes disso a porta chega numa pagina que ainda nao escuta e se perde. O comeco
                // de uma navegacao nao conta: abrir uma tela do app pelo site tambem "navega", e o Chrome cancela.
                NAVIGATION_FINISHED -> { naTela = true; carregada = true; pronta = false; pedeCanal() }
                TAB_SHOWN -> { naTela = true; voltou() }
                TAB_HIDDEN -> { naTela = false; sumiuEm = SystemClock.elapsedRealtime() }
            }
            Log.d(TAG, "evento $navigationEvent, na tela=$naTela, pronta=$pronta")
        }

        override fun onRelationshipValidationResult(relation: Int, requestedOrigin: Uri, result: Boolean, extras: Bundle?) {
            Log.d(TAG, "relacao $relation com $requestedOrigin: $result")
        }

        override fun onMessageChannelReady(extras: Bundle?) {
            pronta = true
            Log.d(TAG, "canal aberto")
            envia(apresentacao())
        }

        override fun onPostMessage(message: String, extras: Bundle?) = recebe(message)
    }

    /** O app abriu o site com esta sessao: a ponte entra na mesma. */
    fun abriu(provedor: String?, id: Int) {
        pr().edit().putString("provedor", provedor).putInt("sessao", id).putLong("quando", System.currentTimeMillis()).apply()
        solta()
        carregada = false
        liga()
    }

    /** O processo do app renasceu com o site ainda aberto. */
    fun retoma() {
        if (sessao != null || ligando) return
        if (System.currentTimeMillis() - pr().getLong("quando", 0) > 24 * 3600_000L) return
        carregada = true                     // a pagina ja estava aberta antes deste processo
        liga()
    }

    private fun liga() {
        val prov = navegador() ?: return
        ligando = try {
            CustomTabsClient.bindCustomTabsService(app, prov, conexao)
        } catch (e: RuntimeException) {
            Log.w(TAG, "nao ligou em $prov", e); false
        }
    }

    private fun solta() {
        if (cliente != null || ligando) try { app.unbindService(conexao) } catch (_: IllegalArgumentException) { }
        cliente = null; sessao = null; ligando = false; pronta = false
    }

    private val conexao = object : CustomTabsServiceConnection() {
        override fun onCustomTabsServiceConnected(name: ComponentName, client: CustomTabsClient) {
            ligando = false
            cliente = client
            client.warmup(0)                 // sem isto o Chrome recusa conferir o endereco e nao abre o canal
            // com o mesmo numero de sessao o Chrome devolve a que ja esta em uso, sem mexer na pagina
            sessao = client.newSession(callback, pr().getInt("sessao", 0))
            sessao?.validateRelationship(CustomTabsService.RELATION_USE_AS_ORIGIN, ORIGEM, null)
            if (carregada) pedeCanal()
        }

        override fun onServiceDisconnected(name: ComponentName) {
            // o Android refaz a ligacao sozinho quando o Chrome volta
            cliente = null; sessao = null; pronta = false
        }
    }

    /**
     * A pagina voltou pra tela. Se ela sumiu e voltou no mesmo instante, foi troca de aba (abriu os Termos por cima e
     * fechou): a pagina de baixo ainda consegue falar, mas o Chrome manda as respostas pra aba que fechou. O canal e'
     * sempre refeito. Nos outros casos a pagina da sinal sozinha ("vis"); se nao der, a conversa caiu e e' refeita.
     */
    private fun voltou() {
        if (!carregada) return
        ouviu = false
        fila.removeCallbacks(confere)
        fila.removeCallbacks(refaz)
        if (SystemClock.elapsedRealtime() - sumiuEm < 500) fila.postDelayed(refaz, 250) else fila.postDelayed(confere, 1500)
    }

    private val fila = Handler(Looper.getMainLooper())
    private val refaz = Runnable { if (naTela) pedeCanal() }
    private val confere = Runnable { if (naTela && !ouviu) pedeCanal() }
    private var sumiuEm = 0L
    private var ouviu = false

    private fun pedeCanal() {
        val s = sessao ?: return
        val ok = s.requestPostMessageChannel(ORIGEM, ORIGEM, Bundle())
        Log.d(TAG, "pediu canal: $ok")
    }

    fun envia(j: JSONObject): Boolean {
        val s = sessao ?: return false
        if (!pronta) return false
        val r = s.postMessage(j.toString(), null)
        if (r != CustomTabsService.RESULT_SUCCESS) Log.d(TAG, "nao entregou (${j.optString("t")}): $r")
        return r == CustomTabsService.RESULT_SUCCESS
    }

    private var contado = ""

    /** Conta de novo quem e' o app se a permissao de avisos ou o widget mudaram desde a ultima vez. */
    fun seMudou() {
        val agora = resumo()
        if (agora != contado) envia(apresentacao())
    }

    private fun resumo() = "${NotificationManagerCompat.from(app).areNotificationsEnabled()} ${SemanaWidget.quantos(app)}"

    private fun apresentacao(): JSONObject { contado = resumo(); return JSONObject()
        .put("t", "oi").put("v", VERSAO)
        .put("app", BuildConfig.VERSION_NAME).put("n", BuildConfig.VERSION_CODE)
        .put("api", Build.VERSION.SDK_INT)
        .put("notif", NotificationManagerCompat.from(app).areNotificationsEnabled())
        .put("widget", SemanaWidget.quantos(app))
        .put("fixa", SemanaWidget.podeFixar(app))
        .put("saude", Saude.estado(app))
        .put("desc", Descanso.estado(app) ?: JSONObject.NULL) }

    private fun recebe(txt: String) {
        val j = try { JSONObject(txt) } catch (_: JSONException) { return }
        ouviu = true
        when (j.optString("t")) {
            "oi" -> { naTela = j.optBoolean("on", naTela); envia(apresentacao()) }
            "surdo" -> pedeCanal()                  // a pagina fala mas nao recebe as respostas
            "vis" -> { naTela = j.optBoolean("on", naTela); if (naTela) seMudou() }      // voltou dos ajustes do Android
            "desc" -> Descanso.doSite(app, j)?.let { envia(it) }
            "desc-x" -> Descanso.cancela(app)
            "desc?" -> envia(JSONObject().put("t", "desc").put("e", Descanso.estado(app) ?: JSONObject.NULL))
            "widget" -> SemanaWidget.guarda(app, j)
            "saude?", "saude-g", "saude-m", "saude-t", "saude-sai" -> Saude.doSite(app, j)
        }
    }
}
