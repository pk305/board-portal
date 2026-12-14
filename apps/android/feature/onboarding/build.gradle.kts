plugins {
    alias(libs.plugins.boardportal.android.feature)
}

android {
    namespace = "ke.co.acentria.boardportal.feature.onboarding"
}

dependencies {
    implementation(libs.androidx.datastore.preferences)
}
