package ke.co.acentria.boardportal.core.common

/**
 * The only logger in the app (detekt forbids android.util.Log.d/i/v elsewhere).
 *
 * ISO/IEC 27001 A.8.15 and A.8.11: the device is not where the audit trail lives; the API
 * writes it. On the device we log as little as possible: release builds keep warnings and
 * errors only, and every message passes through [redact] so tokens, emails and one-time
 * codes never reach logcat.
 */
object Log {
    @Volatile var sink: (level: Int, tag: String, message: String, error: Throwable?) -> Unit = { _, _, _, _ -> }
    @Volatile var verbose: Boolean = false

    const val DEBUG = 3
    const val WARN = 5
    const val ERROR = 6

    fun d(tag: String, message: () -> String) {
        if (verbose) sink(DEBUG, tag, redact(message()), null)
    }

    fun w(tag: String, message: String, error: Throwable? = null) = sink(WARN, tag, redact(message), error)

    fun e(tag: String, message: String, error: Throwable? = null) = sink(ERROR, tag, redact(message), error)

    private val patterns = listOf(
        Regex("""eyJ[\w-]+\.[\w-]+\.[\w-]+""") to "<jwt>",
        Regex("""(?i)(bearer\s+)\S+""") to "$1<token>",
        Regex("""[\w.+-]+@[\w-]+\.[\w.-]+""") to "<email>",
        Regex("""(?i)(X-Amz-Signature=)[0-9a-f]+""") to "$1<sig>",
        Regex("""\b\d{6}\b""") to "<code>",
    )

    fun redact(text: String): String = patterns.fold(text) { acc, (re, sub) -> re.replace(acc, sub) }
}
