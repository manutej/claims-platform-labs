package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.Test;

class AdjudicationCliSmokeTest {
    // ARCHITECTURE.md §4: java -jar parts/adjudication/target/adjudication.jar --plan data/plan
    //   < out/edited.jsonl > out/adjudicated.jsonl
    // One edited-claim record per stdin line, one adjudicated-claim record per stdout line. The fixture slice is the
    // two golden edited-claim examples. The CLI runs in a child JVM on this test's classpath, so a System.exit in the
    // product cannot stop the test run.

    @Test
    void runsOnItsFixtureSliceAndExitsZero() throws Exception {
        AdjSupport.loadOrFail("lab.claims.adjudication.AdjudicationCli");

        Path slice = Files.createTempFile("adj-slice", ".jsonl");
        String lines = Files.readString(AdjSupport.repoRoot().resolve("contracts/examples/edited-claim.01.json")).trim()
                + "\n"
                + Files.readString(AdjSupport.repoRoot().resolve("contracts/examples/edited-claim.02.json")).trim()
                + "\n";
        Files.writeString(slice, lines);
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
        assertEquals(2, stdout.lines().filter(line -> !line.isBlank()).count(),
                "ARCHITECTURE §1: one adjudicated record per input line, so two lines out for two lines in");
    }
}
