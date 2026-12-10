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

/**
 * Test-side access to the adjudication part, so that a missing class or method fails as an assertion (this source
 * still compiles) rather than as a compile error. Entry points, as ruled in spec/WAVE2-RULINGS.md R-1 and R-18:
 *
 * <ul>
 *   <li>{@code lab.claims.adjudication.AdjudicationCli.adjudicateClaim(String editedClaimJson, Path planDir)} returns
 *       one adjudicated-claim record as JSON text. The CLI and HttpMain both call it.</li>
 *   <li>{@code lab.claims.adjudication.HttpMain.start(Path planDir, int port)} returns a started
 *       {@code com.sun.net.httpserver.HttpServer}.</li>
 *   <li>{@code lab.claims.adjudication.AdjudicationCli.main(String[])} takes {@code --plan DIR}, reads one
 *       edited-claim JSON record per stdin line and writes one adjudicated-claim record per stdout line.</li>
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

    /** Runs AdjudicationCli.adjudicateClaim on one edited-claim record and returns the adjudicated record. */
    static JsonNode adjudicate(Path plan, ObjectNode edited) throws Exception {
        Class<?> type = loadOrFail("lab.claims.adjudication.AdjudicationCli");
        Method adjudicateClaim = methodOrFail(type, "adjudicateClaim", String.class, Path.class);
        try {
            String out = (String) adjudicateClaim.invoke(null, JSON.writeValueAsString(edited), plan);
            return JSON.readTree(out);
        } catch (InvocationTargetException thrown) {
            throw new AssertionError("adjudicateClaim threw " + thrown.getCause(), thrown.getCause());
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

    /** Sets the one line of an edited-claim example: date of service, POS and billed amount. */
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

    /** Billing and rendering NPI. ADJ-3 selects the network from the rendering NPI (R-21). */
    static void setNpis(ObjectNode edited, String billingNpi, String renderingNpi) {
        edited.put("billing_npi", billingNpi);
        edited.put("rendering_npi", renderingNpi);
    }
}
