package ke.co.acentria.boardportal.core.network

/**
 * Per-environment settings, provided by :app from BuildConfig (dev, staging, prod flavours).
 * Nothing here is secret: the app ships no API keys. Pins are public-key hashes.
 */
data class NetworkConfig(
    /** e.g. https://portal-api.acentria.co.ke/graphql/ - HTTPS only; the manifest forbids cleartext. */
    val graphqlUrl: String,
    /** Host whose certificate chain is pinned, e.g. portal-api.acentria.co.ke. */
    val pinnedHost: String,
    /**
     * SHA-256 SPKI pins ("sha256/…"): the current key and at least one backup key, so a
     * certificate renewal never locks users out. Empty only in the dev flavour.
     */
    val certificatePins: List<String>,
    val verboseLogging: Boolean,
)
