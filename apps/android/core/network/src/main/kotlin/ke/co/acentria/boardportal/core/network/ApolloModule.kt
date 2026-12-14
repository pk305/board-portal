package ke.co.acentria.boardportal.core.network

import com.apollographql.apollo.ApolloClient
import com.apollographql.apollo.network.okHttpClient
import dagger.Binds
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import okhttp3.CertificatePinner
import okhttp3.ConnectionSpec
import okhttp3.OkHttpClient
import java.util.concurrent.TimeUnit
import javax.inject.Qualifier
import javax.inject.Singleton

/** Client with no auth interceptor: used only to refresh the session. */
@Qualifier @Retention(AnnotationRetention.BINARY) annotation class BareClient

@Module
@InstallIn(SingletonComponent::class)
object ApolloModule {

    /**
     * Transport (ISO/IEC 27001 A.8.20, A.8.24; MASVS-NETWORK-1, -2):
     * TLS 1.2+ with strong suites only (RESTRICTED_TLS), certificate pinning on the API host,
     * no cleartext (also enforced by network_security_config.xml), no HTTP cache, no cookies.
     */
    @Provides @Singleton
    fun okHttp(config: NetworkConfig): OkHttpClient = OkHttpClient.Builder()
        .connectionSpecs(listOf(ConnectionSpec.RESTRICTED_TLS))
        .apply {
            if (config.certificatePins.isNotEmpty()) {
                certificatePinner(
                    CertificatePinner.Builder()
                        .apply { config.certificatePins.forEach { add(config.pinnedHost, it) } }
                        .build(),
                )
            }
        }
        .cache(null)
        .followRedirects(false)
        .followSslRedirects(false)
        .callTimeout(30, TimeUnit.SECONDS)
        .build()

    @Provides @Singleton @BareClient
    fun bareClient(config: NetworkConfig, okHttp: OkHttpClient): ApolloClient = ApolloClient.Builder()
        .serverUrl(config.graphqlUrl)
        .okHttpClient(okHttp)
        .build()

    /**
     * Main client. No normalised cache is configured on purpose: board content is never
     * written to disk on the device (D4). Screens keep data in memory for the session only.
     */
    @Provides @Singleton
    fun apolloClient(config: NetworkConfig, okHttp: OkHttpClient, auth: AuthInterceptor): ApolloClient =
        ApolloClient.Builder()
            .serverUrl(config.graphqlUrl)
            .okHttpClient(okHttp)
            .addInterceptor(auth)
            .build()
}

@Module
@InstallIn(SingletonComponent::class)
internal abstract class NetworkBindings {
    @Binds abstract fun refreshApi(impl: ApolloRefreshApi): RefreshApi
}
