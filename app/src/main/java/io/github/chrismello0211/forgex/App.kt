package io.github.chrismello0211.forgex

import android.app.ActivityManager
import android.app.Application
import android.os.Handler
import android.os.Looper

class App : Application() {
    override fun onCreate() {
        super.onCreate()
        Ponte.prepara(this)
        // O Android pode fechar este processo com o site ainda aberto no Chrome. Quando o Chrome liga de novo no
        // app, a conversa entre os dois e' refeita sem a pessoa precisar reabrir nada.
        Handler(Looper.getMainLooper()).postDelayed({
            val eu = ActivityManager.RunningAppProcessInfo()
            ActivityManager.getMyMemoryState(eu)
            if (eu.importanceReasonCode == ActivityManager.RunningAppProcessInfo.REASON_SERVICE_IN_USE) Ponte.retoma()
        }, 900)
    }
}
