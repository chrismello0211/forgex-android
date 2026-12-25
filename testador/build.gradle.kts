plugins {
    id("com.android.application")
}

// Faz o papel de outro app de saude (a balanca e o relogio) nos testes do emulador. Nada daqui vai pra loja.
android {
    namespace = "io.github.chrismello0211.testador"
    compileSdk = 37
    defaultConfig {
        applicationId = "io.github.chrismello0211.testador"
        minSdk = 34
        targetSdk = 36
        versionCode = 1
        versionName = "1"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    lint { checkReleaseBuilds = false; abortOnError = false }
}

dependencies {
    implementation("androidx.health.connect:connect-client:1.1.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.10.2")
}
