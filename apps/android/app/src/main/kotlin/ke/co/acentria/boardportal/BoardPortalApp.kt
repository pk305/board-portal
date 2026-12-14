package ke.co.acentria.boardportal

import android.app.Application
import android.os.StrictMode
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.HiltAndroidApp
import dagger.hilt.components.SingletonComponent
import ke.co.acentria.boardportal.core.common.Log
import ke.co.acentria.boardportal.core.network.NetworkConfig
import ke.co.acentria.boardportal.feature.papers.PaperFiles
import javax.inject.Inject
import javax.inject.Singleton

@HiltAndroidApp
class BoardPortalApp : Application() {

    @Inject lateinit var paperFiles: PaperFiles

    override fun onCreate() {
        super.onCreate()
        Log.verbose = BuildConfig.DEBUG
        Log.sink = { level, tag, message, error ->
            if (level >= Log.WARN || BuildConfig.DEBUG) android.util.Log.println(level, tag, message + (error?.let { " (${it.javaClass.simpleName})" } ?: ""))
        }
        if (BuildConfig.DEBUG) {
            // Catch cleartext traffic and leaked closeables during development (A.8.28).
            StrictMode.setVmPolicy(StrictMode.VmPolicy.Builder().detectCleartextNetwork().detectLeakedClosableObjects().penaltyLog().build())
        }
        paperFiles.purge()
    }
}

@Module
@InstallIn(SingletonComponent::class)
object AppModule {
    @Provides @Singleton
    fun networkConfig(): NetworkConfig = NetworkConfig(
        graphqlUrl = BuildConfig.GRAPHQL_URL,
        pinnedHost = BuildConfig.PINNED_HOST,
        certificatePins = BuildConfig.CERT_PINS.split(',').map(String::trim).filter(String::isNotEmpty),
        verboseLogging = BuildConfig.DEBUG,
    )
}
