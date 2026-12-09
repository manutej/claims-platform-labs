package lab.claims.edits;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

/**
 * CLI smoke test for parts/edits: the CLI runs on a slice of coded claims with the fictional plan tables and exits 0.
 * The slice is the two committed coded-claim examples, because data/expected/coded.jsonl is built in wave 3.
 * CLI argument order (input, plan directory, output) is not fixed by the spec (ASK in RED-RUN.md).
 */
class EditsCliSmokeTest {

    @TempDir
    Path work;

    @Test
    void runsOnFixtureSliceAndExitsZero() throws IOException, InterruptedException {
        Path input = work.resolve("coded.jsonl");
        Path output = work.resolve("edited.jsonl");
        Files.write(input, List.of(EditsSeam.example("coded-claim.01.json"), EditsSeam.example("coded-claim.02.json")),
                StandardCharsets.UTF_8);

        Path java = Path.of(System.getProperty("java.home"), "bin", "java");
        Process process = new ProcessBuilder(java.toString(), "-cp", System.getProperty("java.class.path"),
                EditsSeam.ENTRY_CLASS, input.toString(), EditsSeam.planDir().toString(), output.toString())
                .redirectErrorStream(true)
                .start();
        String log = new String(process.getInputStream().readAllBytes(), StandardCharsets.UTF_8);
        int exit = process.waitFor();

        assertEquals(0, exit, "EditsCli must exit 0 on the fixture slice; output:\n" + log);
    }
}
