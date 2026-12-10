package lab.claims.contract;

import static org.junit.jupiter.api.Assertions.assertEquals;

import com.fasterxml.jackson.databind.JsonNode;
import java.lang.reflect.Method;
import java.nio.file.Files;
import org.junit.jupiter.api.Test;

class Con2CanonicalFormTest {
    @Test
    void canonicalForms() throws Exception {
        Method normalizeCode = ContractTestSupport.canonicalMethod("normalizeCode", String.class);
        // CON-2 Yes: {"raw": "s72.001a", "code": "S72001A"}
        assertEquals("S72001A", ContractTestSupport.call(normalizeCode, "s72.001a"),
                "CON-2: raw s72.001a must store as S72001A");
        // CON-2 Law: codes are stored upper-case with no dot, so a dotted code loses its dot.
        assertEquals("S72001A", ContractTestSupport.call(normalizeCode, "S72.001A"),
                "CON-2: a dotted code must be stored without its dot");

        // CON-2 Law: the original text stays beside the canonical form as raw, and is never rewritten.
        Method roundTrip = ContractTestSupport.canonicalMethod("roundTrip", String.class, String.class);
        String text = Files.readString(ContractTestSupport.fixtures().resolve("adjudicated-claim.01.json"));
        JsonNode record = ContractTestSupport.JSON.readTree(
                (String) ContractTestSupport.call(roundTrip, "adjudicated-claim", text));
        assertEquals("s72.001a", record.path("diagnoses").get(0).path("raw").asText(),
                "CON-2: raw diagnosis text was rewritten");
        assertEquals("S72001A", record.path("coding").path("diagnoses").get(0).path("code").asText(),
                "CON-2: canonical code is wrong");
    }
}
