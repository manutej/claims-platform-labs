package lab.claims.edits;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

/**
 * CLI smoke test for parts/edits (WAVE2-RULINGS.md R-1, R-15, R-39). The CLI reads coded-claim records on stdin, takes
 * {@code --plan DIR}, and writes edited-claim records to stdout, one per line; logs go to stderr. The oracle is the two
 * golden edited-claim records in contracts/examples, which are the coded-claim examples plus the edits section.
 */
class EditsCliSmokeTest {

    @TempDir
    Path work;

    @Test
    void stdinToStdoutMatchesTheGoldenEditedClaimsAndExitsZero() throws IOException, InterruptedException {
        String input = EditsSeam.example("coded-claim.01.json") + "\n" + EditsSeam.example("coded-claim.02.json") + "\n";
        String expected = EditsSeam.example("edited-claim.01.json") + "\n" + EditsSeam.example("edited-claim.02.json") + "\n";

        Path java = Path.of(System.getProperty("java.home"), "bin", "java");
        Process process = new ProcessBuilder(java.toString(), "-cp", System.getProperty("java.class.path"),
                EditsSeam.ENTRY_CLASS, "--plan", EditsSeam.planDir().toString())
                .redirectError(work.resolve("stderr.log").toFile())
                .start();
        try (OutputStream stdin = process.getOutputStream()) {
            stdin.write(input.getBytes(StandardCharsets.UTF_8));
        } catch (IOException childExitedFirst) {
            // A child that dies before reading stdin is reported by the exit-code assertion below.
        }
        String stdout = new String(process.getInputStream().readAllBytes(), StandardCharsets.UTF_8);
        int exit = process.waitFor();
        String stderr = Files.readString(work.resolve("stderr.log"));

        assertEquals(0, exit, "EditsCli must exit 0 on the golden input; stderr:\n" + stderr);
        assertEquals(expected, stdout, "stdout must be the two golden edited-claim records; stderr:\n" + stderr);
    }
}
