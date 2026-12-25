package io.github.chrismello0211.forgex

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.net.Uri
import android.os.Bundle

/** O Android abre esta tela quando a pessoa toca em "politica de privacidade" na permissao da Saude. */
class PorQueSaudeActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        AlertDialog.Builder(this, android.R.style.Theme_DeviceDefault_Dialog_Alert)
            .setTitle(R.string.saude_titulo)
            .setMessage(R.string.saude_texto)
            .setPositiveButton(R.string.saude_politica) { _, _ ->
                try { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(getString(R.string.politica_url)))) } catch (_: RuntimeException) { }
            }
            .setNegativeButton(R.string.saude_fechar, null)
            .setOnDismissListener { finish() }
            .show()
    }
}
