package io.github.chrismello0211.forgex

import android.app.Activity
import android.os.Bundle

/** Pedidos do site que so uma tela do app pode fazer. forgex://pedido/widget: poe o widget na tela inicial. */
class PedidoActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (intent?.data?.lastPathSegment == "widget") SemanaWidget.pedePraFixar(this)
        finish()
    }
}
