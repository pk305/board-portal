plugins {
    alias(libs.plugins.boardportal.android.application)
    alias(libs.plugins.boardportal.android.compose)
    alias(libs.plugins.boardportal.hilt)
    alias(libs.plugins.kotlin.serialization)
}

android {
    namespace = "ke.co.acentria.boardportal"

    defaultConfig {
        applicationId = "ke.co.acentria.boardportal"   // confirm with Group IT before the first Play upload (D8)
        versionCode = 1
        versionName = "0.1.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    // One build per environment, same code (document 04, P6). Hosts are placeholders until
    // AD1 (Kenyan hosting provider) is decided. Pins: current key plus one backup key.
    flavorDimensions += "env"
    productFlavors {
        create("dev") {
            dimension = "env"
            applicationIdSuffix = ".dev"
            buildConfigField("String", "GRAPHQL_URL", "\"https://portal-api.dev.example.co.ke/graphql/\"")
            buildConfigField("String", "PINNED_HOST", "\"portal-api.dev.example.co.ke\"")
            buildConfigField("String", "CERT_PINS", "\"\"")
        }
        create("staging") {
            dimension = "env"
            applicationIdSuffix = ".staging"
            buildConfigField("String", "GRAPHQL_URL", "\"https://portal-api.staging.example.co.ke/graphql/\"")
            buildConfigField("String", "PINNED_HOST", "\"portal-api.staging.example.co.ke\"")
            buildConfigField("String", "CERT_PINS", "\"sha256/STAGING_PRIMARY=,sha256/STAGING_BACKUP=\"")
        }
        create("prod") {
            dimension = "env"
            buildConfigField("String", "GRAPHQL_URL", "\"https://portal-api.example.co.ke/graphql/\"")
            buildConfigField("String", "PINNED_HOST", "\"portal-api.example.co.ke\"")
            buildConfigField("String", "CERT_PINS", "\"sha256/PROD_PRIMARY=,sha256/PROD_BACKUP=\"")
        }
    }

    signingConfigs {
        create("upload") {
            // Supplied by CI from the protected android-release environment; never committed.
            System.getenv("SIGNING_STORE_FILE")?.let { storeFile = file(it) }
            storePassword = System.getenv("SIGNING_STORE_PASSWORD")
            keyAlias = System.getenv("SIGNING_KEY_ALIAS")
            keyPassword = System.getenv("SIGNING_KEY_PASSWORD")
        }
    }

    buildTypes {
        debug {
            isDebuggable = true
        }
        release {
            // R8 shrinking and obfuscation (MASVS-RESILIENCE-3); mapping.txt kept as a CI artefact.
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            signingConfig = signingConfigs.getByName("upload").takeIf { System.getenv("SIGNING_STORE_FILE") != null }
        }
    }

    packaging {
        resources.excludes += setOf("/META-INF/{AL2.0,LGPL2.1}", "DebugProbesKt.bin")
    }
}

dependencies {
    implementation(project(":core:common"))
    implementation(project(":core:model"))
    implementation(project(":core:data"))
    implementation(project(":core:network"))
    implementation(project(":core:security"))
    implementation(project(":core:designsystem"))

    implementation(project(":feature:onboarding"))
    implementation(project(":feature:auth"))
    implementation(project(":feature:home"))
    implementation(project(":feature:meetings"))
    implementation(project(":feature:papers"))
    implementation(project(":feature:votes"))
    implementation(project(":feature:more"))

    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.lifecycle.runtime.compose)
    implementation(libs.androidx.lifecycle.process)
    implementation(libs.androidx.navigation.compose)
    implementation(libs.androidx.hilt.navigation.compose)
    implementation(libs.kotlinx.serialization.json)

    androidTestImplementation(libs.androidx.test.runner)
}
