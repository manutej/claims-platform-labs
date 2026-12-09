package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.fail;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.io.IOException;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.stream.Stream;

/**
 * Test-side access to the adjudication part, so that a missing class or method fails as an assertion (this source
 * still compiles) rather than as a compile error. Entry points the spec does not name (the interface the green cell
 * must provide; ARCHITECTURE.md §4 says HttpMain "calls the function the CLI calls"):
 *
 * <ul>
 *   <li>{@code lab.claims.adjudication.Adjudicator.adjudicate(String planDir, String editedClaimJson)} returns one
 *       adjudicated-claim record as JSON text. Both the CLI and HttpMain call it.</li>
 *   <li>{@code lab.claims.adjudication.HttpMain.start(String planDir, int port)} returns a started
 *       {@code com.sun.net.httpserver.HttpServer}.</li>
 *   <li>{@code lab.claims.adjudication.AdjudicationCli.main(String[])} reads edited-claim JSON lines on stdin
 *       with {@code --plan <dir>} and writes adjudicated-claim JSON lines to stdout.</li>
 * </ul>
 */
final class AdjSupport {
    static final ObjectMapper JSON = new ObjectMapper();

    private AdjSupport() {}

    static Path repoRoot() {
        Path dir = Path.of("").toAbsolutePath();
        while (dir != null && !Files.exists(dir.resolve("data/plan/benefits.csv"))) {
            dir = dir.getParent();
        }
        if (dir == null) {
            fail("data/plan/benefits.csv not found above the working directory");
        }
        return dir;
    }

    static Path planDir() {
        return repoRoot().resolve("data/plan");
    }

    /** A golden record from contracts/examples, by file stem, for example "edited-claim.01". */
    static ObjectNode example(String stem) throws IOException {
        return (ObjectNode) JSON.readTree(Files.readString(repoRoot().resolve("contracts/examples/" + stem + ".json")));
    }

    static Class<?> loadOrFail(String name) {
        try {
            return Class.forName(name);
        } catch (ClassNotFoundException missing) {
            fail(name + " does not exist yet");
            return null;
        }
    }

    static Method methodOrFail(Class<?> type, String name, Class<?>... parameters) {
        try {
            return type.getMethod(name, parameters);
        } catch (NoSuchMethodException missing) {
            fail(type.getName() + "." + name + " does not exist yet");
            return null;
        }
    }

    /** Runs the adjudication entry point on one edited-claim record and returns the adjudicated record. */
    static JsonNode adjudicate(Path plan, ObjectNode edited) throws Exception {
        Class<?> type = loadOrFail("lab.claims.adjudication.Adjudicator");
        Method adjudicate = methodOrFail(type, "adjudicate", String.class, String.class);
        try {
            String out = (String) adjudicate.invoke(null, plan.toString(), JSON.writeValueAsString(edited));
            return JSON.readTree(out);
        } catch (InvocationTargetException thrown) {
            throw new AssertionError("adjudicate threw " + thrown.getCause(), thrown.getCause());
        }
    }

    /** The adjudication result for one line number; fails as an assertion when the record has none. */
    static JsonNode lineResult(JsonNode adjudicated, int line) {
        for (JsonNode result : adjudicated.path("adjudication").path("lines")) {
            if (result.path("line").asInt() == line) {
                return result;
            }
        }
        fail("adjudicated record has no adjudication result for line " + line);
        return null;
    }

    /** The first adjustment on a line result with this reason code, or null. */
    static JsonNode adjustment(JsonNode lineResult, String reason) {
        for (JsonNode adjustment : lineResult.path("adjustments")) {
            if (reason.equals(adjustment.path("reason").asText())) {
                return adjustment;
            }
        }
        return null;
    }

    /** Sum of amount_cents over the adjustments of one group ("PLAN" or "MEMB"). */
    static long groupTotal(JsonNode lineResult, String group) {
        long total = 0;
        for (JsonNode adjustment : lineResult.path("adjustments")) {
            if (group.equals(adjustment.path("group").asText())) {
                total += adjustment.path("amount_cents").asLong();
            }
        }
        return total;
    }

    /** A copy of the real plan tables, with members.jsonl replaced by the given text. */
    static Path tempPlan(String membersJsonl) throws IOException {
        Path dir = Files.createTempDirectory("adj-plan");
        try (Stream<Path> files = Files.list(planDir())) {
            for (Path file : files.filter(Files::isRegularFile).toList()) {
                Files.copy(file, dir.resolve(file.getFileName()));
            }
        }
        Files.writeString(dir.resolve("members.jsonl"), membersJsonl);
        return dir;
    }

    static String realMembers() throws IOException {
        return Files.readString(planDir().resolve("members.jsonl"));
    }

    /** Sets the one line of an edited-claim example: date of service, POS, units and billed amount. */
    static void setLine(ObjectNode edited, String dos, String pos, long billedCents) {
        ObjectNode line = (ObjectNode) edited.withArray("lines").get(0);
        line.put("dos", dos);
        line.put("pos", pos);
        line.put("billed_cents", billedCents);
    }

    static void setMember(ObjectNode edited, String memberId, String dob) {
        ObjectNode member = (ObjectNode) edited.get("member");
        member.put("member_id", memberId);
        member.put("dob", dob);
    }

    static void setNetworkNpi(ObjectNode edited, String npi) {
        edited.put("billing_npi", npi);
        edited.put("rendering_npi", npi);
    }
}
