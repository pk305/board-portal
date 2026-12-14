package ke.co.acentria.boardportal.core.security

import android.app.Activity
import android.os.Build
import android.view.WindowManager

/**
 * Board papers must not leave the app as screenshots or screen recordings, or show in the
 * recent-apps preview. ISO/IEC 27001 A.5.14, A.8.12 (data leakage prevention); MASVS-PLATFORM-3.
 *
 * FLAG_SECURE is set for the whole activity, not per screen: the app is one activity and
 * every screen past sign-in shows board information.
 */
object ScreenProtection {
    fun apply(activity: Activity) {
        activity.window.setFlags(WindowManager.LayoutParams.FLAG_SECURE, WindowManager.LayoutParams.FLAG_SECURE)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            activity.setRecentsScreenshotEnabled(false)
        }
    }
}
