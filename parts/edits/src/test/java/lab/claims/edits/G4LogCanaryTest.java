package lab.claims.edits;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.util.List;
import org.junit.jupiter.api.Test;

/**
 * G-4 (spec/ONTOLOGY.md G-4): a log line carries IDs, line numbers, stage and law IDs, never claim content.
 *
 * <p>Canary values are the member ID, date of birth, raw diagnosis and billing NPI of coded-claim.01 (contracts
 * examples). The second input line is that record cut off after its member ID, so the stage refuses it and must log a
 * refusal that names line 2 without repeating any of its content.
 */
class G4LogCanaryTest {
    private static final List<String> CANARIES = List.of("ZZM000000010", "1936-01-15", "s72.001a", "1900000010");

    @Test
    void canaryAbsentFromLogs() {
        String good = EditsSeam.example("coded-claim.01.json").strip();
        String bad = good.substring(0, good.indexOf("ZZM000000010") + "ZZM000000010".length());

        ByteArrayOutputStream out = new ByteArrayOutputStream();
        ByteArrayOutputStream errBytes = new ByteArrayOutputStream();
        PrintStream err = new PrintStream(errBytes, true, StandardCharsets.UTF_8);
        InputStream in = new ByteArrayInputStream((good + "\n" + bad + "\n").getBytes(StandardCharsets.UTF_8));

        int code = EditsCli.run(new String[] {"--plan", EditsSeam.planDir().toString()}, in,
                new PrintStream(out, true, StandardCharsets.UTF_8), err);
        String log = errBytes.toString(StandardCharsets.UTF_8);

        assertEquals(1, code, "G-4: the refused input line should end the run with exit 1");
        assertTrue(log.contains("input line 2"), "G-4: the refusal does not name its input line");
        for (String canary : CANARIES) {
            assertFalse(log.contains(canary), "G-4: claim content " + canary + " reached the edits log");
        }
    }
}
