package ke.co.acentria.boardportal.core.common

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class LogTest {
    @Test fun `tokens emails codes and signatures are masked`() {
        val raw = "Bearer abc.def user@acentria.co.ke code 123456 " +
            "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.sig https://s3/x?X-Amz-Signature=deadbeef"
        val out = Log.redact(raw)
        assertFalse(out.contains("abc.def"))
        assertFalse(out.contains("user@acentria.co.ke"))
        assertFalse(out.contains("123456"))
        assertFalse(out.contains("deadbeef"))
        assertFalse(out.contains("eyJhbGciOiJIUzI1NiJ9"))
    }

    @Test fun `plain text is unchanged`() {
        assertEquals("Meeting opened", Log.redact("Meeting opened"))
    }
}
