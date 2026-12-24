package io.github.chrismello0211.forgex

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.os.SystemClock
import android.provider.Settings
import androidx.core.app.NotificationManagerCompat

/**
 * Pedidos do site que so uma tela do app pode fazer ao Android. Transparente: por baixo continua o ForgeX.
 *
 * - forgex://pedido/widget: poe o widget na tela inicial
 * - forgex://pedido/avisos: permissao de notificacoes (a contagem do descanso depende dela)
 */
class PedidoActivity : Activity() {
    private var quando = 0L

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        when (intent?.data?.lastPathSegment) {
            "widget" -> { SemanaWidget.pedePraFixar(this); finish() }
            "avisos" -> if (savedInstanceState == null) avisos()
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

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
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
