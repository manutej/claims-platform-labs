package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;

class Adj4EligibilityTest {
    // ADJ-4 Law: a line is payable only if coverage_start <= DOS <= coverage_end and (date_of_death is empty or
    // DOS <= date_of_death), read from members.jsonl. Otherwise it is denied with PLAN-131 (reason_codes.csv:
    // "Not covered on date of service", law ADJ-4).
    //
    // The members in data/plan/members.jsonl do not match the ADJ-4 examples: ZZM000000042 has coverage_end null there
    // (the example says 2026-12-31), and ZZM000000077 is not in the file at all. So this test writes a temp plan
    // directory whose members.jsonl holds exactly the two members the examples name, with the example values.
    // Recorded as a data note in parts/adjudication/RED-RUN.md.

    private static Path plan() throws Exception {
        String members =
                // ADJ-4 Yes: member ZZM000000042, coverage 2025-01-01 to 2026-12-31, no date of death.
                "{\"member_id\":\"ZZM000000042\",\"dob\":\"2007-12-20\",\"plan_id\":\"QF-STANDARD\","
                + "\"coverage_start\":\"2025-01-01\",\"coverage_end\":\"2026-12-31\",\"date_of_death\":null,"
                + "\"deductible_met_cents\":50000,\"sex\":\"M\"}\n"
                // ADJ-4 No: member ZZM000000077, date of death 2026-03-14. Coverage is open-ended.
                + "{\"member_id\":\"ZZM000000077\",\"dob\":\"1958-06-12\",\"plan_id\":\"QF-STANDARD\","
                + "\"coverage_start\":\"2025-01-01\",\"coverage_end\":null,\"date_of_death\":\"2026-03-14\","
                + "\"deductible_met_cents\":0,\"sex\":\"F\"}\n";
        return AdjSupport.tempPlan(members);
    }

    /** A record for the given member and date of service; received_date is set after every date used here. */
    private static ObjectNode claim(String memberId, String dob, String dos) throws Exception {
        ObjectNode claim = AdjSupport.example("edited-claim.01");
        AdjSupport.setMember(claim, memberId, dob);
        AdjSupport.setLine(claim, dos, "11", 20000);
        claim.put("received_date", "2027-01-15");
        return claim;
    }

    @Test
    void coverageAndDeathAreJudgedOnDateOfService() throws Exception {
        Path plan = plan();

        // ADJ-4 Yes: member ZZM000000042, coverage 2025-01-01 to 2026-12-31, DOS 2026-12-31: payable.
        JsonNode payable = AdjSupport.adjudicate(plan, claim("ZZM000000042", "2007-12-20", "2026-12-31"));
        JsonNode payableLine = AdjSupport.lineResult(payable, 1);
        assertNull(AdjSupport.adjustment(payableLine, "PLAN-131"),
                "ADJ-4 Yes: DOS 2026-12-31 is the last covered day (coverage_end is inclusive), so no PLAN-131");
        assertTrue(payableLine.path("paid_cents").asLong() > 0,
                "ADJ-4 Yes: a covered line is payable, so it pays something");

        // ADJ-4 No: member ZZM000000077, date of death 2026-03-14, DOS 2026-03-20: denied with ADJ-4 (PLAN-131).
        JsonNode dead = AdjSupport.adjudicate(plan, claim("ZZM000000077", "1958-06-12", "2026-03-20"));
        JsonNode deadLine = AdjSupport.lineResult(dead, 1);
        JsonNode deathDenial = AdjSupport.adjustment(deadLine, "PLAN-131");
        assertNotNull(deathDenial, "ADJ-4 No: a service after date of death is denied with PLAN-131");
        assertEquals("ADJ-4", deathDenial.path("law").asText(), "ADJ-4 No: the denial names law ADJ-4");
        assertEquals(0L, deadLine.path("paid_cents").asLong(), "ADJ-4 No: a denied line pays nothing");

        // ADJ-4 Law, coverage end: a DOS after coverage_end (2026-12-31) is not covered. The statement gives this
        // boundary; no Yes or No example names it.
        JsonNode afterEnd = AdjSupport.adjudicate(plan, claim("ZZM000000042", "2007-12-20", "2027-01-01"));
        JsonNode afterEndDenial = AdjSupport.adjustment(AdjSupport.lineResult(afterEnd, 1), "PLAN-131");
        assertNotNull(afterEndDenial, "ADJ-4 Law: DOS 2027-01-01 is after coverage_end 2026-12-31 and is denied with PLAN-131");
        assertEquals("ADJ-4", afterEndDenial.path("law").asText(), "ADJ-4 Law: the coverage denial names law ADJ-4");
    }
}
