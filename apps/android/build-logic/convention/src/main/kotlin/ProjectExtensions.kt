import com.android.build.api.dsl.ApplicationExtension
import com.android.build.api.dsl.LibraryExtension
import org.gradle.api.JavaVersion
import org.gradle.api.Project
import org.gradle.api.artifacts.VersionCatalog
import org.gradle.api.artifacts.VersionCatalogsExtension
import org.gradle.kotlin.dsl.getByType
import org.gradle.kotlin.dsl.withType
import org.jetbrains.kotlin.gradle.dsl.JvmTarget
import org.jetbrains.kotlin.gradle.tasks.KotlinCompile

internal val Project.libs: VersionCatalog
    get() = extensions.getByType<VersionCatalogsExtension>().named("libs")

internal fun VersionCatalog.version(name: String): String = findVersion(name).get().requiredVersion

internal fun VersionCatalog.library(name: String) = findLibrary(name).get()

/*
 * Settings shared by the app and every Android library module. Written once per extension
 * type rather than against CommonExtension, whose type parameters changed in AGP 9.
 */
internal fun Project.configureAndroidCommon(android: ApplicationExtension) {
    android.compileSdk = libs.version("compileSdk").toInt()
    android.defaultConfig.minSdk = libs.version("minSdk").toInt()
    android.compileOptions.sourceCompatibility = JavaVersion.VERSION_17
    android.compileOptions.targetCompatibility = JavaVersion.VERSION_17
    android.lint.applyPolicy()
    configureKotlin()
}

internal fun Project.configureAndroidCommon(android: LibraryExtension) {
    android.compileSdk = libs.version("compileSdk").toInt()
    android.defaultConfig.minSdk = libs.version("minSdk").toInt()
    android.compileOptions.sourceCompatibility = JavaVersion.VERSION_17
    android.compileOptions.targetCompatibility = JavaVersion.VERSION_17
    android.lint.applyPolicy()
    android.testOptions.unitTests.isReturnDefaultValues = true
    configureKotlin()
}

// Secure coding (ISO/IEC 27001 A.8.28): lint findings break the build.
private fun com.android.build.api.dsl.Lint.applyPolicy() {
    warningsAsErrors = true
    abortOnError = true
    checkDependencies = true
    disable += setOf("GradleDependency", "NewerVersionAvailable", "AndroidGradlePluginVersion")
}

private fun Project.configureKotlin() {
    tasks.withType<KotlinCompile>().configureEach {
        compilerOptions {
            jvmTarget.set(JvmTarget.JVM_17)
            allWarningsAsErrors.set(true)
        }
    }
}
