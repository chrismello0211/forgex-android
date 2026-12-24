package io.github.chrismello0211.forgex

import androidx.browser.customtabs.CustomTabsCallback
import com.google.androidbrowserhelper.trusted.SessionStore
import com.google.androidbrowserhelper.trusted.SharedPreferencesTokenStore
import com.google.androidbrowserhelper.trusted.TwaLauncher

/** Abre o ForgeX em tela cheia (Trusted Web Activity) e entrega a sessao pra [Ponte]. */
class LauncherActivity : com.google.androidbrowserhelper.trusted.LauncherActivity() {

    // sem o "QualityEnforcer" padrao: ele fecha o app quando o site responde erro ou esta sem internet
    override fun getCustomTabsCallback(): CustomTabsCallback = Ponte.callback

    override fun createTwaLauncher(): TwaLauncher {
        val id = SessionStore.makeSessionId(taskId)
        val abridor = TwaLauncher(
            this, metadata?.launchingBrowser, id, SharedPreferencesTokenStore(this), metadata?.launchingBrowserToken,
        )
        Ponte.abriu(abridor.providerPackage, id)
        return abridor
    }
}
