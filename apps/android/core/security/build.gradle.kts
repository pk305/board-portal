// Device-side protection: token storage in the Android Keystore, screen protection,
// session state. No UI, no network.
plugins {
    alias(libs.plugins.boardportal.android.library)
    alias(libs.plugins.boardportal.hilt)
}

android {
    namespace = "ke.co.acentria.boardportal.core.security"
}

dependencies {
    implementation(project(":core:common"))
    implementation(libs.androidx.datastore.preferences)
    implementation(libs.kotlinx.coroutines.android)
}
