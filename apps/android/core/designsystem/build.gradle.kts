// Acentria brand for Compose: colours, Aptos type, shapes and the shared components drawn in
// the Android designs (Board Portal Android designs canvas).
plugins {
    alias(libs.plugins.boardportal.android.library)
    alias(libs.plugins.boardportal.android.compose)
}

android {
    namespace = "ke.co.acentria.boardportal.core.designsystem"
}

dependencies {
    implementation(project(":core:common"))
}
