package lab.claims.edits;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.fail;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.io.IOException;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * Test-side seam for the edits stage (EDT-1 to EDT-3). The product entry point does not exist yet, so it is found by
 * reflection: a missing class or method fails the test with an assertion message and the test source still compiles.
 *
 * <p>Entry point the tests expect (not fixed by the spec; ASK in RED-RUN.md):
 * {@code lab.claims.edits.EditsCli.editClaim(String codedClaimJson, Path planDir)}, returning one edited-claim record
 * (contracts/edited-claim.schema.json) as a JSON string. Tables are read from {@code data/plan/} in the repository.
 */
final class EditsSeam {
    static final String ENTRY_CLASS = "lab.claims.edits.EditsCli";
    static final String ENTRY_METHOD = "editClaim";

    private static final ObjectMapper JSON = new ObjectMapper();

    private EditsSeam() {}

    /** One billed line: date of service, procedure, units and modifiers. */
    record Line(String dos, String procedure, int units, List<String> modifiers) {}

    static Line line(String dos, String procedure, int units, String... modifiers) {
        return new Line(dos, procedure, units, Arrays.asList(modifiers));
    }

    static Path repoRoot() {
        return Path.of(System.getProperty("basedir", "."), "..", "..").toAbsolutePath().normalize();
    }

    static Path planDir() {
        return repoRoot().resolve("data/plan");
    }

    /**
     * A coded-claim record in the shape of contracts/examples/coded-claim.01.json: accepted coding, one diagnosis,
     * and the given lines numbered 1, 2, ... in order. Modifiers are written sorted (CON-2).
     */
    static String codedClaim(String claimId, Line... lines) {
        ObjectNode root = JSON.createObjectNode();
        root.put("schema_version", "1.0");
        root.put("claim_id", claimId);
        root.put("received_date", "2026-12-01");
        ObjectNode member = root.putObject("member");
        member.put("member_id", "ZZM000000010");
        member.put("dob", "1936-01-15");
        root.put("billing_npi", "1900000010");
        root.put("rendering_npi", "1900000010");
        root.putArray("diagnoses").addObject().put("seq", 1).put("raw", "s72.001a");
        ArrayNode nodes = root.putArray("lines");
        for (int i = 0; i < lines.length; i++) {
            Line billed = lines[i];
            ObjectNode node = nodes.addObject();
            node.put("line", i + 1);
            node.put("dos", billed.dos());
            node.put("pos", "11");
            node.put("procedure", billed.procedure());
            ArrayNode modifiers = node.putArray("modifiers");
            billed.modifiers().stream().sorted().forEach(modifiers::add);
            node.put("units", billed.units());
            node.put("billed_cents", 18500L);
            node.putArray("dx").add(1);
        }
        ObjectNode coding = root.putObject("coding");
        coding.put("release_id", "icd10cm-fy2027");
        coding.put("status", "accepted");
        coding.putArray("diagnoses").addObject().put("seq", 1).put("code", "S72001A");
        return root.toString();
    }

    /** Reads a committed golden example (contracts/examples/NAME) as a string. */
    static String example(String name) {
        try {
            return Files.readString(repoRoot().resolve("contracts/examples").resolve(name)).strip();
        } catch (IOException e) {
            return fail("cannot read contracts/examples/" + name + ": " + e.getMessage());
        }
    }

    /** Runs the edits stage on one coded-claim record and returns the parsed edited-claim record. */
    static JsonNode edit(String codedClaimJson) {
        Method method = entryMethod(entryClass());
        String out;
        try {
            out = (String) method.invoke(null, codedClaimJson, planDir());
        } catch (IllegalAccessException e) {
            return fail("edits entry point is not accessible: " + e.getMessage());
        } catch (InvocationTargetException e) {
            return fail("edits stage threw " + e.getCause(), e.getCause());
        }
        try {
            return JSON.readTree(out);
        } catch (JsonProcessingException e) {
            return fail("edits stage did not return JSON: " + e.getOriginalMessage());
        }
    }

    private static Class<?> entryClass() {
        try {
            return Class.forName(ENTRY_CLASS);
        } catch (ClassNotFoundException e) {
            return fail(ENTRY_CLASS + " is not built yet: the edits stage has no entry point (EDT-1 to EDT-3 red)");
        }
    }

    private static Method entryMethod(Class<?> cli) {
        try {
            return cli.getMethod(ENTRY_METHOD, String.class, Path.class);
        } catch (NoSuchMethodException e) {
            return fail(ENTRY_CLASS + " has no " + ENTRY_METHOD + "(String, Path) yet (EDT-1 to EDT-3 red)");
        }
    }

    /** The edited record's result for one line, or a failure when the line is missing. */
    static JsonNode result(JsonNode edited, int line) {
        List<JsonNode> matches = new ArrayList<>();
        for (JsonNode node : edited.path("edits").path("lines")) {
            if (node.path("line").asInt() == line) {
                matches.add(node);
            }
        }
        assertEquals(1, matches.size(), "edits.lines must hold exactly one result for line " + line);
        return matches.get(0);
    }

    static void assertPass(JsonNode edited, int line) {
        assertEquals("pass", result(edited, line).path("status").asText("missing"), "line " + line + " status");
    }

    /** A denial with the law and reason named; both are fixed by the law's statement or its Yes example. */
    static void assertDeny(JsonNode edited, int line, String law, String reason) {
        JsonNode node = result(edited, line);
        assertEquals("deny", node.path("status").asText("missing"), "line " + line + " status");
        assertEquals(law, node.path("law").asText("missing"), "line " + line + " law");
        assertEquals(reason, node.path("reason").asText("missing"), "line " + line + " reason");
    }

    /** A denial whose law is not asserted: used only where the spec and its example disagree (see RED-RUN.md ASK). */
    static void assertDenied(JsonNode edited, int line) {
        JsonNode node = result(edited, line);
        assertEquals("deny", node.path("status").asText("missing"), "line " + line + " status");
        assertFalse(node.path("law").asText("").isEmpty(), "line " + line + " must name a law");
    }
}
