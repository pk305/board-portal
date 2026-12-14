package ke.co.acentria.boardportal.core.designsystem

import androidx.compose.runtime.Composable
import androidx.compose.ui.res.stringResource
import ke.co.acentria.boardportal.core.common.AppError

/** The single mapping from [AppError] to what the user reads. */
@Composable
fun AppError.message(): String = when (this) {
    AppError.Offline -> stringResource(R.string.error_offline)
    AppError.InsecureConnection -> stringResource(R.string.error_insecure)
    AppError.SessionExpired -> stringResource(R.string.error_session)
    AppError.SignInFailed -> stringResource(R.string.error_sign_in)
    AppError.NotAllowed -> stringResource(R.string.error_not_allowed)
    is AppError.Rejected -> message
    AppError.Unexpected -> stringResource(R.string.error_unexpected)
}
