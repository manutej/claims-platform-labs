package lab.claims.contract;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;

import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import org.junit.jupiter.api.Test;

class Con1RoundTripTest {
    @Test
    void everyExampleRoundTrips() throws Exception {
        // CON-1 Law: each side must read every example and write it back byte-identically.
        // CON-1 Yes: adjudicated-claim.01.json round-trips through lab.claims.contract.
        Method roundTrip = ContractTestSupport.canonicalMethod("roundTrip", String.class, String.class);
        List<Path> examples = ContractTestSupport.examples();
        assertFalse(examples.isEmpty(), "CON-1: no examples under acceptance/fixtures/contract");
        for (Path example : examples) {
            String text = Files.readString(example);
            String written = (String) ContractTestSupport.call(
                    roundTrip, ContractTestSupport.schemaName(example), text);
            assertEquals(text, written,
                    "CON-1: " + example.getFileName() + " does not write back byte-identically");
        }
    }
}
