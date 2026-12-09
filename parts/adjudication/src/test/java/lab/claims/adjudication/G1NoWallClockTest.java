package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Pattern;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;

/**
 * G-1 (spec/ONTOLOGY.md G-1): no decision reads the system clock; the same input gives the same output on any day.
 *
 * <p>A JVM cannot be given a forced clock in-process, so the test has two halves. The source half fails on any clock
 * read in the product sources of the three Java parts that decide anything. The behaviour half uses a line whose
 * law answer is fixed by its dates (ADJ-1: received &lt;= DOS plus one calendar year): received 2026-09-01 for DOS
 * 2025-10-01 is timely, because the last timely day is 2026-10-01. A wall-clock read in place of the received date
 * would judge it late on any run after 2026-10-01.
 */
class G1NoWallClockTest {
    private static final Pattern CLOCK_READ =
            Pattern.compile("\\.now\\(|currentTimeMillis|nanoTime|new Date\\(|\\bClock\\.|Instant\\.now");

    @Test
    void fixedClockDoesNotChangeOutput() throws Exception {
        List<String> reads = new ArrayList<>();
        for (String part : List.of("parts/adjudication", "parts/edits", "libs/contract-java")) {
            Path src = AdjSupport.repoRoot().resolve(part).resolve("src/main/java");
            try (Stream<Path> files = Files.walk(src)) {
                for (Path file : files.filter(p -> p.toString().endsWith(".java")).toList()) {
                    List<String> lines = Files.readAllLines(file);
                    for (int i = 0; i < lines.size(); i++) {
                        if (CLOCK_READ.matcher(lines.get(i)).find()) {
                            reads.add(file + ":" + (i + 1) + ": " + lines.get(i).strip());
                        }
                    }
                }
            }
        }
        assertTrue(reads.isEmpty(), "G-1: product source reads the system clock: " + reads);

        ObjectNode edited = AdjSupport.example("edited-claim.01");
        edited.put("received_date", "2026-09-01");
        ((ObjectNode) edited.withArray("lines").get(0)).put("dos", "2025-10-01");
        JsonNode adjudicated = AdjSupport.adjudicate(AdjSupport.planDir(), edited);
        JsonNode line = AdjSupport.lineResult(adjudicated, 1);
        assertNull(AdjSupport.adjustment(line, "PLAN-129"),
                "G-1/ADJ-1: received 2026-09-01 is timely for DOS 2025-10-01 (last timely day 2026-10-01); "
                        + "the line was judged late, which means a clock was read instead of the received date");
    }
}
