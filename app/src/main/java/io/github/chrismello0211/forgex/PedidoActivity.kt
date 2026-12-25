package io.github.chrismello0211.forgex

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.os.SystemClock
import android.provider.Settings
import android.util.Log
import androidx.core.app.NotificationManagerCompat
import androidx.health.connect.client.HealthConnectClient
import androidx.health.connect.client.PermissionController

/**
 * Pedidos do site que so uma tela do app pode fazer ao Android. Transparente: por baixo continua o ForgeX.
 *
 * - forgex://pedido/widget: poe o widget na tela inicial
 * - forgex://pedido/avisos: permissao de notificacoes (a contagem do descanso depende dela)
 * - forgex://pedido/saude: tela do Android em que a pessoa escolhe o que o ForgeX grava e le na Saude
 * - forgex://pedido/saude-ajustes: a mesma escolha, depois
 */
class PedidoActivity : Activity() {
    private var quando = 0L

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        when (intent?.data?.lastPathSegment) {
            "widget" -> { SemanaWidget.pedePraFixar(this); finish() }
            "avisos" -> if (savedInstanceState == null) avisos()
            "saude" -> if (savedInstanceState == null) saude()
            "saude-ajustes" -> { saudeAjustes(); finish() }
            else -> finish()
        }
    }

    private fun avisos() {
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            quando = SystemClock.elapsedRealtime()
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)
        } else {
            if (!NotificationManagerCompat.from(this).areNotificationsEnabled()) ajustes()
            encerra()
        }
    }

    // ---- Saude
    private var tentou = false

    private fun saude() {
        when (Saude.estado(this)) {
            "ok" -> {
                quando = SystemClock.elapsedRealtime()
                try {
                    // no Android 14+ sao permissoes comuns, com uma tela propria do sistema; antes, uma tela do app da Saude
                    if (Build.VERSION.SDK_INT >= 34) requestPermissions(Saude.pedidos.toTypedArray(), 2)
                    else @Suppress("DEPRECATION") startActivityForResult(PermissionController.createRequestPermissionResultContract().createIntent(this, Saude.pedidos), 2)
                } catch (_: RuntimeException) { saudeAjustes(); finish() }
            }
            "instalar" -> {
                val loja = Intent(Intent.ACTION_VIEW, android.net.Uri.parse("market://details?id=com.google.android.apps.healthdata&url=healthconnect%3A%2F%2Fonboarding"))
                    .setPackage("com.android.vending").putExtra("overlay", true).putExtra("callerId", packageName)
                try { startActivity(loja) } catch (_: RuntimeException) { }
                finish()
            }
            else -> finish()
        }
    }

    private fun saudeAjustes() {
        val minhas = if (Build.VERSION.SDK_INT >= 34) Intent("android.health.connect.action.MANAGE_HEALTH_PERMISSIONS").putExtra(Intent.EXTRA_PACKAGE_NAME, packageName) else null
        for (i in listOfNotNull(minhas, Intent(HealthConnectClient.ACTION_HEALTH_CONNECT_SETTINGS)))
            try { startActivity(i); return } catch (_: RuntimeException) { }
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) = saudeRespondida()

    private fun saudeRespondida() {
        Saude.conta(this, true)
        finish()
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        if (requestCode == 2) {
            val ms = SystemClock.elapsedRealtime() - quando
            Log.i("ForgeXSaude", "pedido respondido em $ms ms: ${grantResults.count { it == PackageManager.PERMISSION_GRANTED }} de ${grantResults.size}")
            // vazio nao e' recusa: o Android interrompeu a tela (memoria curta, outra janela por cima). Pede mais uma vez
            if (grantResults.isEmpty() && !tentou) { tentou = true; window.decorView.postDelayed({ if (!isFinishing) saude() }, 600); return }
            // recusou de vez em outra ocasiao: o Android responde na hora, sem perguntar. So resta a tela da Saude
            if (grantResults.none { it == PackageManager.PERMISSION_GRANTED } && ms < 1000) saudeAjustes()
            saudeRespondida(); return
        }
        val sim = grantResults.firstOrNull() == PackageManager.PERMISSION_GRANTED
        // ja recusada duas vezes: o Android responde na hora, sem perguntar. So resta a tela de ajustes
        if (!sim && SystemClock.elapsedRealtime() - quando < 400) ajustes()
        encerra()
    }

    private fun ajustes() {
        val i = if (Build.VERSION.SDK_INT >= 26) Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, packageName)
        else Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, android.net.Uri.fromParts("package", packageName, null))
        try { startActivity(i) } catch (_: RuntimeException) { }
    }

    private fun encerra() {
        Ponte.seMudou()
        finish()
    }
}
