package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.junit.jupiter.api.Test;

class Adj1TimelyFilingTest {
    // ADJ-1 Law: a line is timely when received_date <= DOS plus one calendar year (29 February plus one year is
    // 28 February). A late line is denied with reason PLAN-129 under law ADJ-1 (reason_codes.csv: PLAN-129 "Filed
    // after the timely filing limit", law ADJ-1).
    // Base record: contracts/examples/edited-claim.01.json (ZZ120, POS 11, member ZZM000000010, which is covered
    // from 2025-01-01 in data/plan/members.jsonl:10). Only dos and received_date are changed below.

    @Test
    void anniversaryDayIsTimelyNextDayIsLate() throws Exception {
        // ADJ-1 Yes: DOS 2025-11-03, received 2026-11-03: timely.
        ObjectNode anniversary = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(anniversary, "2025-11-03", "11", 18500);
        anniversary.put("received_date", "2026-11-03");
        JsonNode timely = AdjSupport.adjudicate(AdjSupport.planDir(), anniversary);
        JsonNode timelyLine = AdjSupport.lineResult(timely, 1);
        assertNull(AdjSupport.adjustment(timelyLine, "PLAN-129"),
                "ADJ-1 Yes: received on the anniversary of the DOS is timely, so PLAN-129 must not appear");
        assertTrue(timelyLine.path("paid_cents").asLong() > 0,
                "ADJ-1 Yes: a timely line is not denied, so it is payable");

        // ADJ-1 Yes: DOS 2027-03-10, received 2028-03-10 (366 days, across 29 February 2028): timely.
        ObjectNode acrossLeapDay = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(acrossLeapDay, "2027-03-10", "11", 18500);
        acrossLeapDay.put("received_date", "2028-03-10");
        JsonNode leapTimely = AdjSupport.adjudicate(AdjSupport.planDir(), acrossLeapDay);
        assertNull(AdjSupport.adjustment(AdjSupport.lineResult(leapTimely, 1), "PLAN-129"),
                "ADJ-1 Yes: DOS 2027-03-10 received 2028-03-10 is timely across 29 February");

        // ADJ-1 No: DOS 2025-11-03, received 2026-11-04: denied with ADJ-1, PLAN-129.
        ObjectNode oneDayLate = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(oneDayLate, "2025-11-03", "11", 18500);
        oneDayLate.put("received_date", "2026-11-04");
        JsonNode late = AdjSupport.adjudicate(AdjSupport.planDir(), oneDayLate);
        JsonNode lateLine = AdjSupport.lineResult(late, 1);
        JsonNode lateDenial = AdjSupport.adjustment(lateLine, "PLAN-129");
        assertNotNull(lateDenial, "ADJ-1 No: received one day after the anniversary must carry PLAN-129");
        assertEquals("ADJ-1", lateDenial.path("law").asText(),
                "ADJ-1 No: the late line's denial must name law ADJ-1");
        assertEquals(0L, lateLine.path("paid_cents").asLong(),
                "ADJ-1 No: a denied line pays nothing");
        // R-35 (spec/WAVE2-RULINGS.md): a denied line has allowed_cents 0, a denial, and exactly one PLAN adjustment
        // equal to billed_cents (18500, edited-claim.01 line 1 as set above) with the same law and reason.
        assertEquals(0L, lateLine.path("allowed_cents").asLong(),
                "R-35: a denied line has allowed_cents 0");
        assertEquals(1, lateLine.path("adjustments").size(),
                "R-35: a denied line has exactly one adjustment");
        assertEquals("PLAN", lateDenial.path("group").asText(), "R-35: the denial adjustment is a PLAN adjustment");
        assertEquals(18500L, lateDenial.path("amount_cents").asLong(),
                "R-35: the PLAN adjustment equals billed_cents 18500");
        assertEquals("ADJ-1", lateLine.path("denial").path("law").asText(),
                "R-35: the denial names law ADJ-1");

        // ADJ-1 Law, 29 February rule: 29 February 2028 plus one calendar year is 28 February 2029. The statement
        // gives this boundary; no Yes or No example covers it.
        ObjectNode leapDay = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(leapDay, "2028-02-29", "11", 18500);
        leapDay.put("received_date", "2029-02-28");
        JsonNode leapOut = AdjSupport.adjudicate(AdjSupport.planDir(), leapDay);
        assertNull(AdjSupport.adjustment(AdjSupport.lineResult(leapOut, 1), "PLAN-129"),
                "ADJ-1 Law: DOS 2028-02-29 received 2029-02-28 is the anniversary and is timely");

        ObjectNode leapDayLate = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(leapDayLate, "2028-02-29", "11", 18500);
        leapDayLate.put("received_date", "2029-03-01");
        JsonNode leapLate = AdjSupport.adjudicate(AdjSupport.planDir(), leapDayLate);
        assertNotNull(AdjSupport.adjustment(AdjSupport.lineResult(leapLate, 1), "PLAN-129"),
                "ADJ-1 Law: DOS 2028-02-29 received 2029-03-01 is one day after the anniversary and is late");
    }
}
