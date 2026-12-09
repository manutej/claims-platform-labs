package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.fasterxml.jackson.databind.JsonNode;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.Test;

class AdjudicationCliSmokeTest {
    // ARCHITECTURE.md §4 and R-1: java -cp ... AdjudicationCli --plan data/plan < edited.jsonl > adjudicated.jsonl
    // One edited-claim record per stdin line, one adjudicated-claim record per stdout line, logs on stderr.
    // Fixture slice: the two golden edited-claim examples (R-5, R-39). Expected stdout (R-18): the golden
    // contracts/examples/adjudicated-claim.01.json followed by adjudicated-claim.02.json, compared as JSON per line.
    // The CLI runs in a child JVM on this test's classpath, so a System.exit in the product cannot stop the run.

    @Test
    void runsOnItsFixtureSliceAndExitsZero() throws Exception {
        AdjSupport.loadOrFail("lab.claims.adjudication.AdjudicationCli");

        Path root = AdjSupport.repoRoot();
        Path slice = Files.createTempFile("adj-slice", ".jsonl");
        Files.writeString(slice,
                Files.readString(root.resolve("contracts/examples/edited-claim.01.json")).trim() + "\n"
                + Files.readString(root.resolve("contracts/examples/edited-claim.02.json")).trim() + "\n");
        Path stderr = Files.createTempFile("adj-cli", ".err");

        Path java = Path.of(System.getProperty("java.home"), "bin", "java");
        Process process = new ProcessBuilder(
                java.toString(),
                "-cp", System.getProperty("java.class.path"),
                "lab.claims.adjudication.AdjudicationCli",
                "--plan", AdjSupport.planDir().toString())
                .redirectInput(slice.toFile())
                .redirectError(stderr.toFile())
                .start();
        String stdout = new String(process.getInputStream().readAllBytes(), StandardCharsets.UTF_8);
        boolean finished = process.waitFor(120, TimeUnit.SECONDS);

        assertTrue(finished, "AdjudicationCli did not finish within 120 seconds");
        assertEquals(0, process.exitValue(),
                "AdjudicationCli must exit 0 on its fixture slice; stderr: " + Files.readString(stderr));

        List<String> lines = stdout.lines().filter(line -> !line.isBlank()).toList();
        assertEquals(2, lines.size(), "ARCHITECTURE §1: one adjudicated record per input line, so two lines out");
        assertEquals(AdjSupport.example("adjudicated-claim.01"), AdjSupport.JSON.readTree(lines.get(0)),
                "R-18: stdout line 1 is contracts/examples/adjudicated-claim.01.json");
        JsonNode golden02 = AdjSupport.example("adjudicated-claim.02");
        assertEquals(golden02, AdjSupport.JSON.readTree(lines.get(1)),
                "R-18: stdout line 2 is contracts/examples/adjudicated-claim.02.json");
    }
}
