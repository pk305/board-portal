// Repositories: the only layer that sees generated GraphQL models. It maps them to
// core:model types and Apollo responses to Outcome/AppError.
plugins {
    alias(libs.plugins.boardportal.android.library)
    alias(libs.plugins.boardportal.hilt)
}

android {
    namespace = "ke.co.acentria.boardportal.core.data"
}

dependencies {
    api(project(":core:model"))
    api(project(":core:common"))
    implementation(project(":core:network"))
    implementation(project(":core:security"))
    implementation(libs.kotlinx.coroutines.android)
    implementation(libs.okhttp)
}
