package ke.co.acentria.boardportal

import android.Manifest
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import dagger.hilt.android.AndroidEntryPoint
import ke.co.acentria.boardportal.core.designsystem.BoardPortalTheme
import ke.co.acentria.boardportal.core.security.ScreenProtection
import ke.co.acentria.boardportal.navigation.BoardPortalRoot

@AndroidEntryPoint
class MainActivity : ComponentActivity() {

    private var afterPermission: (() -> Unit)? = null

    private val notificationPermission =
        registerForActivityResult(ActivityResultContracts.RequestPermission()) { _ ->
            // Granted or not, onboarding continues to sign-in.
            afterPermission?.invoke()
            afterPermission = null
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        ScreenProtection.apply(this)     // before any content is drawn
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        setContent {
            BoardPortalTheme {
                BoardPortalRoot(requestNotifications = ::requestNotifications)
            }
        }
    }

    private fun requestNotifications(then: () -> Unit) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) return then()
        afterPermission = then
        notificationPermission.launch(Manifest.permission.POST_NOTIFICATIONS)
    }
}
