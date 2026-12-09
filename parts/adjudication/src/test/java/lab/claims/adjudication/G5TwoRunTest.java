package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;

import com.fasterxml.jackson.databind.JsonNode;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.Test;

/**
 * G-5 (spec/ONTOLOGY.md G-5): a stage is a pure, repeatable function. Two runs on the same input give identical bytes,
 * and the output order equals the input order.
 *
 * <p>Each run is a fresh JVM, so an identity-hash or other per-process ordering cannot hide inside one run. The input
 * is edited-claim.01 then edited-claim.02; claim 02 has two lines, so line order inside a claim is checked too.
 */
class G5TwoRunTest {
    @Test
    void twoRunsAreByteIdenticalInInputOrder() throws Exception {
        String first = recordLine("edited-claim.01");
        String second = recordLine("edited-claim.02");
        byte[] input = (first + "\n" + second + "\n").getBytes(StandardCharsets.UTF_8);
        Path plan = AdjSupport.planDir();

        byte[] runA = runFreshJvm(plan, input);
        byte[] runB = runFreshJvm(plan, input);
        assertArrayEquals(runA, runB, "G-5: two runs of the same input give different bytes");

        List<JsonNode> outputs = new ArrayList<>();
        for (String text : new String(runA, StandardCharsets.UTF_8).split("\n")) {
            outputs.add(AdjSupport.JSON.readTree(text));
        }
        List<JsonNode> inputs = List.of(AdjSupport.JSON.readTree(first), AdjSupport.JSON.readTree(second));
        assertEquals(inputs.size(), outputs.size(), "G-5: one output record is expected per input record");
        for (int i = 0; i < inputs.size(); i++) {
            JsonNode in = inputs.get(i);
            JsonNode out = outputs.get(i);
            assertEquals(in.path("claim_id").asText(), out.path("claim_id").asText(),
                    "G-5: output claim order differs from input order at record " + (i + 1));
            assertEquals(lineNumbers(in.path("lines")), lineNumbers(out.path("adjudication").path("lines")),
                    "G-5: adjudication lines of record " + (i + 1) + " are not in input order");
        }
    }

    private static List<Integer> lineNumbers(JsonNode lines) {
        List<Integer> numbers = new ArrayList<>();
        for (JsonNode line : lines) {
            numbers.add(line.path("line").asInt());
        }
        return numbers;
    }

    private static byte[] runFreshJvm(Path plan, byte[] stdin) throws IOException, InterruptedException {
        Path java = Path.of(System.getProperty("java.home"), "bin", "java");
        Process process = new ProcessBuilder(java.toString(), "-cp", System.getProperty("java.class.path"),
                AdjudicationCli.class.getName(), "--plan", plan.toString())
                .redirectError(ProcessBuilder.Redirect.INHERIT)
                .start();
        try (OutputStream toChild = process.getOutputStream()) {
            toChild.write(stdin);
        }
        byte[] out = process.getInputStream().readAllBytes();
        assertEquals(0, process.waitFor(), "G-5: the adjudication run exited non-zero");
        return out;
    }

    private static String recordLine(String stem) throws IOException {
        return Files.readString(AdjSupport.repoRoot().resolve("contracts/examples/" + stem + ".json")).strip();
    }
}
