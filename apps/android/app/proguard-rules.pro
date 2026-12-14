# R8 rules for the release build.
# Apollo, Hilt, Compose and kotlinx.serialization ship their own consumer rules.
# Keep type-safe navigation routes (serialised by name).
-keep @kotlinx.serialization.Serializable class ke.co.acentria.boardportal.** { *; }

# Strip any remaining android.util.Log calls below WARN from release code.
-assumenosideeffects class android.util.Log {
    public static int v(...);
    public static int d(...);
    public static int i(...);
}
