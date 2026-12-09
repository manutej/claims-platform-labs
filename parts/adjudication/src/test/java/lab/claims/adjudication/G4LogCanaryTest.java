package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import org.junit.jupiter.api.Test;

/**
 * G-4 (spec/ONTOLOGY.md G-4): a log line carries IDs, line numbers, stage and law IDs, never claim content.
 *
 * <p>Canary values are the member ID, date of birth, raw diagnosis, and billing NPI of edited-claim.01 (contracts
 * examples). The second input line is that record with a type error, so the stage refuses it and must log a refusal
 * that names line 2 without repeating any of its content.
 */
class G4LogCanaryTest {
    private static final List<String> CANARIES = List.of("ZZM000000010", "1936-01-15", "s72.001a", "1900000010");

    @Test
    void canaryAbsentFromLogs() throws IOException {
        String good = recordLine("edited-claim.01");
        String bad = good.replace("\"billed_cents\":18500", "\"billed_cents\":\"ZZM000000010\"");
        assertTrue(!bad.equals(good), "test setup: the billed_cents value was not found in edited-claim.01");

        ByteArrayOutputStream out = new ByteArrayOutputStream();
        ByteArrayOutputStream errBytes = new ByteArrayOutputStream();
        PrintStream err = new PrintStream(errBytes, true, StandardCharsets.UTF_8);
        InputStream in = new ByteArrayInputStream((good + "\n" + bad + "\n").getBytes(StandardCharsets.UTF_8));

        int code = AdjudicationCli.run(new String[] {"--plan", AdjSupport.planDir().toString()}, in, out, err);
        String log = errBytes.toString(StandardCharsets.UTF_8);

        assertEquals(1, code, "G-4: the refused input line should end the run with exit 1");
        assertTrue(log.contains("input line 2"), "G-4: the refusal does not name its input line");
        for (String canary : CANARIES) {
            assertFalse(log.contains(canary), "G-4: claim content " + canary + " reached the adjudication log");
        }
    }

    private static String recordLine(String stem) throws IOException {
        String text = Files.readString(AdjSupport.repoRoot().resolve("contracts/examples/" + stem + ".json"));
        return text.strip();
    }
}
