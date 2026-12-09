package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.Test;

class HttpMainArgsTest {
    // spec/WAVE2-RULINGS.md, Adjudication ASK 8 (ruled at HEAD 32bb30d) and R-1: HttpMain.main follows the stage CLIs'
    // exit codes. An unknown flag, or a flag with no value, is a usage error: exit 2, with the flag named on stderr.
    //
    // main calls System.exit, so it runs in a child JVM on this test's classpath (the same pattern as
    // AdjudicationCliSmokeTest). Nothing here needs a product symbol at compile time.
    //
    // Expected red on the current code, and why: `--bogus` already exits 2, but HttpMain.main prints nothing, so the
    // stderr check fails. `--port` with no value is skipped by the `i + 1 < args.length` loop, so the server starts and
    // never exits; the child is destroyed after the timeout and the exit-2 check fails.

    private static final long TIMEOUT_SECONDS = 20;

    /** Runs HttpMain.main in a child JVM. Returns the exit code, or -1 if it had to be destroyed. */
    private static int run(Path stderr, String... args) throws Exception {
        Path java = Path.of(System.getProperty("java.home"), "bin", "java");
        List<String> command = new ArrayList<>();
        command.add(java.toString());
        command.add("-cp");
        command.add(System.getProperty("java.class.path"));
        command.add("lab.claims.adjudication.HttpMain");
        command.addAll(List.of(args));
        Process process = new ProcessBuilder(command)
                .redirectInput(ProcessBuilder.Redirect.from(Path.of("/dev/null").toFile()))
                .redirectOutput(ProcessBuilder.Redirect.DISCARD)
                .redirectError(stderr.toFile())
                .start();
        if (!process.waitFor(TIMEOUT_SECONDS, TimeUnit.SECONDS)) {
            process.destroyForcibly();
            process.waitFor(10, TimeUnit.SECONDS);
            return -1;
        }
        return process.exitValue();
    }

    @Test
    void unknownFlagAndFlagWithoutValueAreUsageErrorsThatNameTheFlag() throws Exception {
        AdjSupport.loadOrFail("lab.claims.adjudication.HttpMain");
        String plan = AdjSupport.planDir().toString();

        // Case 1 (R-1, ASK 8): an unknown flag exits 2 and names "--bogus" on stderr.
        Path stderr1 = Files.createTempFile("httpmain-bogus", ".err");
        int exit1 = run(stderr1, "--plan", plan, "--bogus", "1");
        assertEquals(2, exit1, "ASK 8 / R-1: an unknown flag is a usage error and exits 2");
        assertTrue(Files.readString(stderr1).contains("--bogus"),
                "ASK 8 / R-1: stderr names the unknown flag --bogus; stderr was: " + Files.readString(stderr1));

        // Case 2 (R-1, ASK 8): a flag with no value exits 2 and names "--port" on stderr. A trailing "--port" must not
        // be dropped and must not start the server on 8080.
        Path stderr2 = Files.createTempFile("httpmain-novalue", ".err");
        int exit2 = run(stderr2, "--plan", plan, "--port");
        assertEquals(2, exit2,
                "ASK 8 / R-1: a flag with no value is a usage error and exits 2 (-1 means it did not exit within "
                        + TIMEOUT_SECONDS + " seconds, so the server started)");
        assertTrue(Files.readString(stderr2).contains("--port"),
                "ASK 8 / R-1: stderr names the flag --port; stderr was: " + Files.readString(stderr2));
    }
}
