package lab.claims.contract;

import static org.junit.jupiter.api.Assertions.assertEquals;

import com.fasterxml.jackson.databind.JsonNode;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.util.Iterator;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;
import org.junit.jupiter.api.Test;

class Con3AppendOnlyTest {
    @Test
    void earlierSectionsUntouched() throws Exception {
        // CON-3 Law: a stage adds one section and leaves every earlier section byte-identical.
        Method roundTrip = ContractTestSupport.canonicalMethod("roundTrip", String.class, String.class);
        var fixtures = ContractTestSupport.fixtures();
        JsonNode coded = ContractTestSupport.JSON.readTree((String) ContractTestSupport.call(
                roundTrip, "coded-claim", Files.readString(fixtures.resolve("coded-claim.01.json"))));
        JsonNode adjudicated = ContractTestSupport.JSON.readTree((String) ContractTestSupport.call(
                roundTrip, "adjudicated-claim", Files.readString(fixtures.resolve("adjudicated-claim.01.json"))));

        // CON-3 Yes: the coding section of an adjudicated record equals the coding section the coding stage wrote.
        assertEquals(coded.get("coding"), adjudicated.get("coding"),
                "CON-3: the adjudicated coding section differs from the coding stage's section");

        // CON-3 Law: every earlier top-level section is unchanged by the later stages.
        Iterator<String> earlier = coded.fieldNames();
        while (earlier.hasNext()) {
            String section = earlier.next();
            assertEquals(coded.get(section), adjudicated.get(section),
                    "CON-3: earlier section '" + section + "' was rewritten by a later stage");
        }

        // CON-3 Law: the later stages add exactly edits and adjudication at the top level.
        Set<String> added = new TreeSet<>();
        adjudicated.fieldNames().forEachRemaining(added::add);
        coded.fieldNames().forEachRemaining(added::remove);
        assertEquals(new TreeSet<>(List.of("adjudication", "edits")), added,
                "CON-3: top-level sections added are wrong");
    }
}
