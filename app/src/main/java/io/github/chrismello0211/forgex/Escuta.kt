package io.github.chrismello0211.forgex

import android.app.Service
import android.content.Intent
import android.os.Binder
import android.os.Bundle
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.support.customtabs.ICustomTabsCallback
import android.support.customtabs.IPostMessageService
import androidx.annotation.RequiresApi
import androidx.browser.customtabs.PostMessageService
import androidx.core.app.AppComponentFactory

/**
 * Recebe do Chrome as mensagens da pagina.
 *
 * O servico original devolve a mensagem pro "endereco de retorno" criado quando o app abriu. Se o Android fechou o
 * processo do app e abriu outro, esse endereco morreu e a mensagem se perde, com o site ainda na tela. Aqui ela vai
 * direto pra [Ponte] do processo atual. So aceita do navegador que abriu o site.
 */
internal class Escuta : PostMessageService() {
    private val fila = Handler(Looper.getMainLooper())

    private val original by lazy { IPostMessageService.Stub.asInterface(super.onBind(null)) }

    private val porta = object : IPostMessageService.Stub() {
        override fun getInterfaceVersion(): Int = original.interfaceVersion

        override fun onMessageChannelReady(callback: ICustomTabsCallback?, extras: Bundle?) {
            if (doNavegador()) fila.post { Ponte.callback.onMessageChannelReady(extras) }
        }

        override fun onPostMessage(callback: ICustomTabsCallback?, message: String?, extras: Bundle?) {
            if (message != null && doNavegador()) fila.post { Ponte.callback.onPostMessage(message, extras) }
        }
    }

    private fun doNavegador(): Boolean {
        val quem = packageManager.getPackagesForUid(Binder.getCallingUid()) ?: return false
        return Ponte.navegador() in quem
    }

    override fun onBind(intent: Intent?): IBinder = porta
}

/** O Chrome so liga no servico pelo nome da classe original; esta fabrica entrega a [Escuta] no lugar (Android 9+). */
@RequiresApi(28)
internal class Fabrica : AppComponentFactory() {
    override fun instantiateServiceCompat(cl: ClassLoader, className: String, intent: Intent?): Service =
        if (className == PostMessageService::class.java.name) Escuta() else super.instantiateServiceCompat(cl, className, intent)
}
