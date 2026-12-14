// GraphQL client. Generates typed Kotlin models from backend/schema.graphql (copied into
// src/main/graphql/schema.graphqls; CI fails if the copy drifts) and the operations next to it.
plugins {
    alias(libs.plugins.boardportal.android.library)
    alias(libs.plugins.boardportal.hilt)
    alias(libs.plugins.apollo)
}

android {
    namespace = "ke.co.acentria.boardportal.core.network"
}

apollo {
    service("portal") {
        packageName.set("ke.co.acentria.boardportal.core.network.graphql")
        schemaFiles.from(file("src/main/graphql/schema.graphqls"))
        srcDir("src/main/graphql")
        // Scalars arrive as ISO strings; core:data parses them into java.time types at the edge.
        mapScalarToKotlinString("UUID")
        mapScalarToKotlinString("DateTime")
        mapScalarToKotlinString("Date")
        mapScalarToKotlinString("Decimal")
        // Fail the build on any deprecated field use so schema clean-ups surface early.
        failOnWarnings.set(true)
        generateOptionalOperationVariables.set(false)
    }
}

dependencies {
    api(libs.apollo.runtime)
    implementation(project(":core:common"))
    implementation(project(":core:security"))
    implementation(libs.okhttp)
    implementation(libs.kotlinx.coroutines.android)

    testImplementation(libs.apollo.testing)
    testImplementation(libs.okhttp.mockwebserver)
}
