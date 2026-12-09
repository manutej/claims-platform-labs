package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.junit.jupiter.api.Test;

class Adj4EligibilityTest {
    // ADJ-4 Law (spec/ONTOLOGY.md, as amended by R-23): a line is payable only if coverage_start <= DOS <= coverage_end
    // and (date_of_death is empty or DOS <= date_of_death), read from members.jsonl. Otherwise it is denied with
    // PLAN-131 under law ADJ-4. An empty coverage_end never ends. A member with no row is not covered.
    //
    // Members, real rows in data/plan/members.jsonl (R-23):
    //   :13 ZZM000000013 (dob 1948-02-03, QF-STANDARD, coverage from 2025-01-01, date_of_death 2026-03-15, met 0)
    //   :16 ZZM000000016 (dob 1979-03-21, QF-STANDARD, coverage 2025-01-01 to 2026-05-31, met 50000)
    // Base record: contracts/examples/edited-claim.01.json, ZZ120 POS 11 billed 20000, NPIs 1900000010 (in).
    // received_date 2027-01-15 on every case, so timeliness (ADJ-1) never decides these cases.
    // A denied line has a "denial" object (ONTOLOGY ADJ preamble); a payable line has none.

    private static ObjectNode claim(String memberId, String dob, String dos) throws Exception {
        ObjectNode claim = AdjSupport.example("edited-claim.01");
        AdjSupport.setMember(claim, memberId, dob);
        AdjSupport.setLine(claim, dos, "11", 20000);
        claim.put("received_date", "2027-01-15");
        return claim;
    }

    @Test
    void coverageAndDeathAreJudgedOnDateOfService() throws Exception {
        // ADJ-4 Yes: member ZZM000000016, coverage 2025-01-01 to 2026-05-31, DOS 2026-05-31: payable.
        JsonNode lastDay = AdjSupport.adjudicate(AdjSupport.planDir(), claim("ZZM000000016", "1979-03-21", "2026-05-31"));
        JsonNode lastDayLine = AdjSupport.lineResult(lastDay, 1);
        assertNull(AdjSupport.adjustment(lastDayLine, "PLAN-131"),
                "ADJ-4 Yes: DOS 2026-05-31 is coverage_end, which is inclusive, so no PLAN-131");
        assertNull(lastDayLine.get("denial"), "ADJ-4 Yes: the covered line is not denied");
        assertTrue(lastDayLine.path("paid_cents").asLong() > 0,
                "ADJ-4 Yes: a covered line is payable, so it pays something (deductible already met at 50000)");

        // ADJ-4 Yes: member ZZM000000013, date of death 2026-03-15, DOS 2026-03-15: payable. The deductible (50000,
        // met 0) takes the whole 18500 allowed amount, so paid is 0. Payable here means not denied, so paid is not
        // asserted (R-23).
        JsonNode deathDay = AdjSupport.adjudicate(AdjSupport.planDir(), claim("ZZM000000013", "1948-02-03", "2026-03-15"));
        JsonNode deathDayLine = AdjSupport.lineResult(deathDay, 1);
        assertNull(AdjSupport.adjustment(deathDayLine, "PLAN-131"),
                "ADJ-4 Yes: DOS equal to date_of_death is still covered, so no PLAN-131");
        assertNull(deathDayLine.get("denial"), "ADJ-4 Yes: the line on the date of death is not denied");

        // ADJ-4 No: member ZZM000000013, date of death 2026-03-15, DOS 2026-03-16: denied with ADJ-4 (PLAN-131).
        JsonNode afterDeath = AdjSupport.adjudicate(AdjSupport.planDir(), claim("ZZM000000013", "1948-02-03", "2026-03-16"));
        JsonNode afterDeathLine = AdjSupport.lineResult(afterDeath, 1);
        JsonNode deathDenial = AdjSupport.adjustment(afterDeathLine, "PLAN-131");
        assertNotNull(deathDenial, "ADJ-4 No: a service after date of death is denied with PLAN-131");
        assertEquals("ADJ-4", deathDenial.path("law").asText(), "ADJ-4 No: the denial names law ADJ-4");
        assertEquals(0L, afterDeathLine.path("paid_cents").asLong(), "ADJ-4 No: a denied line pays nothing");

        // ADJ-4 No: member ZZM000000016, DOS 2026-06-01: after coverage_end 2026-05-31, denied with ADJ-4 (PLAN-131).
        JsonNode afterEnd = AdjSupport.adjudicate(AdjSupport.planDir(), claim("ZZM000000016", "1979-03-21", "2026-06-01"));
        JsonNode afterEndLine = AdjSupport.lineResult(afterEnd, 1);
        JsonNode endDenial = AdjSupport.adjustment(afterEndLine, "PLAN-131");
        assertNotNull(endDenial, "ADJ-4 No: DOS 2026-06-01 is after coverage_end 2026-05-31 and is denied with PLAN-131");
        assertEquals("ADJ-4", endDenial.path("law").asText(), "ADJ-4 No: the coverage denial names law ADJ-4");
        assertEquals(0L, afterEndLine.path("paid_cents").asLong(), "ADJ-4 No: a denied line pays nothing");
    }
}
