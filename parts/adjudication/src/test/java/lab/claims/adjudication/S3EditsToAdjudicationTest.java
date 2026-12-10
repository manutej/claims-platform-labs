package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.assertEquals;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.junit.jupiter.api.Test;

/**
 * S-3 (spec/ONTOLOGY.md, section S): edits to adjudication, Java to Java. A line denied by edits has paid_cents 0 and
 * exactly one PLAN adjustment equal to billed_cents that carries the edit's law ID. Composes EDT-1..3, ADJ-3 and G-6.
 *
 * <p>Yes case (ONTOLOGY.md S-3): ZZ121 denied under EDT-1 gives PLAN-110, 9000, law EDT-1. The edited-claim input is
 * built from contracts/examples/edited-claim.01.json with that edits result written in: the edits stage's own output is
 * not on this module's classpath (parts/adjudication depends on contract-java only). The reason PLAN-110 and law EDT-1
 * come from data/plan/reason_codes.csv line 9.
 */
class S3EditsToAdjudicationTest {

    @Test
    void editDenialsCarryThroughWithLaw() throws Exception {
        ObjectNode edited = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(edited, "2026-11-11", "11", 9000L);
        ((ObjectNode) edited.path("lines").get(0)).put("procedure", "ZZ121");
        ObjectNode editLine = (ObjectNode) edited.path("edits").path("lines").get(0);
        editLine.put("status", "deny");
        editLine.put("law", "EDT-1");
        editLine.put("reason", "PLAN-110");

        JsonNode adjudicated = AdjSupport.adjudicate(AdjSupport.planDir(), edited);
        JsonNode line = AdjSupport.lineResult(adjudicated, 1);

        assertEquals(0L, line.path("paid_cents").asLong(-1), "S-3: a line denied by edits is paid 0");
        assertEquals(0L, line.path("allowed_cents").asLong(-1), "S-3: a line denied by edits is allowed 0");
        assertEquals(1, line.path("adjustments").size(),
                "S-3: exactly one PLAN adjustment on a denied line");

        JsonNode adjustment = line.path("adjustments").get(0);
        assertEquals("PLAN", adjustment.path("group").asText("missing"), "S-3: the adjustment group is PLAN");
        assertEquals(9000L, adjustment.path("amount_cents").asLong(-1),
                "S-3: the one PLAN adjustment equals billed_cents (9000)");
        assertEquals("PLAN-110", adjustment.path("reason").asText("missing"), "S-3: reason PLAN-110 from the edit");
        assertEquals("EDT-1", adjustment.path("law").asText("missing"),
                "S-3: the adjustment carries the edit's law ID EDT-1, not ADJ-2 or any other law");

        JsonNode denial = line.path("denial");
        assertEquals("EDT-1", denial.path("law").asText("missing"), "S-3: the denial names the edit's law EDT-1");
        assertEquals("PLAN-110", denial.path("reason").asText("missing"), "S-3: the denial names reason PLAN-110");
    }
}
