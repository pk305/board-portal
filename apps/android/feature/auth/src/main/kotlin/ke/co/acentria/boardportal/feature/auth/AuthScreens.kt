package ke.co.acentria.boardportal.feature.auth

import android.content.ActivityNotFoundException
import android.content.Intent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.autofill.ContentType
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentType
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.unit.dp
import androidx.core.net.toUri
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.navigation.NavGraphBuilder
import androidx.navigation.compose.composable
import kotlinx.serialization.Serializable
import ke.co.acentria.boardportal.core.designsystem.Brand
import ke.co.acentria.boardportal.core.designsystem.ErrorBanner
import ke.co.acentria.boardportal.core.designsystem.Kicker
import ke.co.acentria.boardportal.core.designsystem.PrimaryButton
import ke.co.acentria.boardportal.core.designsystem.R as DsR
import ke.co.acentria.boardportal.core.designsystem.RedBar
import ke.co.acentria.boardportal.core.designsystem.message

@Serializable data object SignInRoute

fun NavGraphBuilder.signInScreen(onSignedIn: () -> Unit) {
    composable<SignInRoute> { AuthFlow(onSignedIn) }
}

@Composable
fun AuthFlow(onSignedIn: () -> Unit, vm: AuthViewModel = hiltViewModel()) {
    val ui by vm.ui.collectAsStateWithLifecycle()
    LaunchedEffect(ui.screen) { if (ui.screen == AuthScreen.Done) onSignedIn() }

    BrandFrame {
        ui.error?.let { ErrorBanner(it.message()) }
        when (val s = ui.screen) {
            AuthScreen.Credentials -> CredentialsForm(ui.busy, vm::signIn)
            is AuthScreen.Mfa -> CodeForm("Two-step verification", "Enter the 6-digit code from your authenticator app.", ui.busy, vm::verify, vm::backToCredentials)
            is AuthScreen.Enrol -> EnrolForm(s, ui.busy, vm::verify)
            is AuthScreen.ChangePassword -> ChangePasswordForm(ui.busy, vm::changePassword)
            AuthScreen.Done -> Unit
        }
    }
}

/** Black brand panel on top, white sheet below, as in the approved sign-in design. */
@Composable
private fun BrandFrame(content: @Composable () -> Unit) {
    Column(Modifier.fillMaxSize().background(Color.White).verticalScroll(rememberScrollState()).imePadding()) {
        Column(Modifier.fillMaxWidth().background(Brand.InkPanel).padding(28.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            // Logo: res/drawable/logo_red_white.xml, converted from the official SVG (never redrawn).
            Kicker("Board portal")
            Text("Secure governance for the group's boards and committees.", style = MaterialTheme.typography.headlineSmall, color = Color.White)
            RedBar()
        }
        Column(Modifier.padding(24.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
            content()
            Text(stringResource(DsR.string.restricted_notice), style = MaterialTheme.typography.bodySmall, color = Brand.Grey,
                modifier = Modifier.align(Alignment.CenterHorizontally))
        }
    }
}

@Composable
private fun CredentialsForm(busy: Boolean, onSubmit: (String, String) -> Unit) {
    var email by rememberSaveable { mutableStateOf("") }
    var password by remember { mutableStateOf("") }          // not saveable: never written to the saved-state bundle
    var show by remember { mutableStateOf(false) }
    var showReset by remember { mutableStateOf(false) }

    Text("Sign in", style = MaterialTheme.typography.headlineMedium)
    Text("Use your work email and password.", color = Brand.Grey)
    OutlinedTextField(
        email, { email = it }, label = { Text("Work email") }, singleLine = true,
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email, imeAction = ImeAction.Next),
        modifier = Modifier.fillMaxWidth().semantics { contentType = ContentType.EmailAddress },
    )
    OutlinedTextField(
        password, { password = it }, label = { Text("Password") }, singleLine = true,
        visualTransformation = if (show) VisualTransformation.None else PasswordVisualTransformation(),
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, imeAction = ImeAction.Done),
        trailingIcon = { TextButton({ show = !show }) { Text(if (show) "Hide" else "Show") } },
        modifier = Modifier.fillMaxWidth().semantics { contentType = ContentType.Password },
    )
    TextButton({ showReset = true }) { Text("Forgot password?", color = Brand.DeepRed) }
    if (showReset) Text("Passwords are reset by the company secretary. Contact them and they will issue a one-time password.", style = MaterialTheme.typography.bodyMedium)
    // "Trust this device for 30 days" is not shown: the API has no trusted-device support yet (D1).
    PrimaryButton("Continue", onClick = { onSubmit(email, password); password = "" }, loading = busy)
    Text("Protected by two-step verification", style = MaterialTheme.typography.bodySmall, color = Brand.Grey,
        modifier = Modifier.align(Alignment.CenterHorizontally))
}

@Composable
private fun CodeForm(title: String, body: String, busy: Boolean, onSubmit: (String) -> Unit, onBack: (() -> Unit)?) {
    var code by remember { mutableStateOf("") }
    Text(title, style = MaterialTheme.typography.headlineMedium)
    Text(body, color = Brand.Grey)
    OutlinedTextField(
        code, { if (it.length <= 6 && it.all(Char::isDigit)) code = it }, label = { Text("Verification code") }, singleLine = true,
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword, imeAction = ImeAction.Done),
        modifier = Modifier.fillMaxWidth().semantics { contentType = ContentType.SmsOtpCode },
    )
    PrimaryButton("Verify", onClick = { onSubmit(code) }, enabled = code.length == 6, loading = busy)
    Text("Lost your phone or authenticator? The company secretary can reset two-step verification for you.", style = MaterialTheme.typography.bodyMedium, color = Brand.Grey)
    onBack?.let { TextButton(it) { Text("Use a different account") } }
}

@Composable
private fun EnrolForm(screen: AuthScreen.Enrol, busy: Boolean, onSubmit: (String) -> Unit) {
    val context = LocalContext.current
    Text("Set up two-step verification", style = MaterialTheme.typography.headlineMedium)
    Text("Add the portal to your authenticator app, then enter the code it shows.", color = Brand.Grey)
    screen.enrolment?.let { e ->
        PrimaryButton("Open authenticator app", onClick = {
            try { context.startActivity(Intent(Intent.ACTION_VIEW, e.otpauthUri.toUri())) } catch (_: ActivityNotFoundException) { /* key shown below */ }
        })
        Box(Modifier.fillMaxWidth().background(Brand.Page, MaterialTheme.shapes.small).padding(14.dp)) {
            Column { Text("Or enter this key", style = MaterialTheme.typography.bodySmall, color = Brand.Grey); Text(e.secret.chunked(4).joinToString(" "), style = MaterialTheme.typography.titleSmall) }
        }
    }
    CodeForm("", "", busy, onSubmit, onBack = null)
}

@Composable
private fun ChangePasswordForm(busy: Boolean, onSubmit: (String) -> Unit) {
    var first by remember { mutableStateOf("") }
    var second by remember { mutableStateOf("") }
    Text("Choose a new password", style = MaterialTheme.typography.headlineMedium)
    Text("Your one-time password has to be replaced before you continue.", color = Brand.Grey)
    OutlinedTextField(first, { first = it }, label = { Text("New password") }, singleLine = true, visualTransformation = PasswordVisualTransformation(),
        modifier = Modifier.fillMaxWidth().semantics { contentType = ContentType.NewPassword })
    OutlinedTextField(second, { second = it }, label = { Text("Repeat new password") }, singleLine = true, visualTransformation = PasswordVisualTransformation(),
        modifier = Modifier.fillMaxWidth().semantics { contentType = ContentType.NewPassword })
    Row(Modifier.height(4.dp)) {}
    // Strength rules are enforced by the API (M01); the app only checks that both entries match.
    PrimaryButton("Save and continue", onClick = { onSubmit(first) }, enabled = first.isNotEmpty() && first == second, loading = busy)
}
