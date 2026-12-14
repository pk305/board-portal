// Acentria Group Board Portal - Android client.
// Module graph: app -> feature:* -> core:data -> core:network / core:security -> core:model, core:common.
// Features never depend on each other; navigation between them lives in :app.

pluginManagement {
    includeBuild("build-logic")
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    // Supply chain (ISO/IEC 27001 A.8.28, A.8.30): only these repositories, never per-module ones.
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "acentria-board-portal"

enableFeaturePreview("TYPESAFE_PROJECT_ACCESSORS")

include(":app")

include(":core:common")
include(":core:model")
include(":core:security")
include(":core:network")
include(":core:data")
include(":core:designsystem")

include(":feature:onboarding")
include(":feature:auth")
include(":feature:home")
include(":feature:meetings")
include(":feature:papers")
include(":feature:votes")
include(":feature:more")
