package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.junit.jupiter.api.Test;

class Adj2PricingTest {
    // ADJ-2 Law: allowed_cents = min(billed_cents, fee(code, rate_class, DOS) * units), where rate_class is read from
    // data/plan/pos_rate_class.csv. A place of service missing from that table denies the line; there is no default.
    // Base record: contracts/examples/edited-claim.01.json (ZZ120, 1 unit, DOS 2026-11-11, member ZZM000000010).
    // Billed amount 20000 is used so that min() picks the fee, never the billed amount.
    // Fee rows: data/plan/fee_schedule.csv:67 (ZZ120 nonfacility 2025-10-01 18500), :68 (ZZ120 facility 11200).
    // Rate classes: data/plan/pos_rate_class.csv:3 (11 nonfacility), :5 (10 nonfacility), :8 (22 facility).
    // Denial reason: data/plan/reason_codes.csv PLAN-130 "No price for this place of service", law ADJ-2.

    @Test
    void rateClassComesFromTheTable() throws Exception {
        // ADJ-2 Yes: ZZ120, POS 11: non-facility fee 18500.
        ObjectNode nonFacility = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(nonFacility, "2026-11-11", "11", 20000);
        JsonNode priced11 = AdjSupport.adjudicate(AdjSupport.planDir(), nonFacility);
        assertEquals(18500L, AdjSupport.lineResult(priced11, 1).path("allowed_cents").asLong(),
                "ADJ-2 Yes: POS 11 is nonfacility, so ZZ120 is allowed at 18500");

        // ADJ-2 Yes: ZZ120, POS 22: facility fee 11200.
        ObjectNode facility = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(facility, "2026-11-11", "22", 20000);
        JsonNode priced22 = AdjSupport.adjudicate(AdjSupport.planDir(), facility);
        assertEquals(11200L, AdjSupport.lineResult(priced22, 1).path("allowed_cents").asLong(),
                "ADJ-2 Yes: POS 22 is facility, so ZZ120 is allowed at 11200");

        // ADJ-2 No refuses "POS 10 priced as facility because it is not 11". The table says POS 10 is nonfacility
        // (pos_rate_class.csv:5), so the allowed amount is the nonfacility fee 18500, not 11200.
        ObjectNode pos10 = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(pos10, "2026-11-11", "10", 20000);
        JsonNode priced10 = AdjSupport.adjudicate(AdjSupport.planDir(), pos10);
        assertEquals(18500L, AdjSupport.lineResult(priced10, 1).path("allowed_cents").asLong(),
                "ADJ-2 No: POS 10 is in the table as nonfacility, so it is allowed at 18500 and not at the facility 11200");

        // ADJ-2 No: "POS 98 (not in the table) priced at all". The line is denied with ADJ-2 and nothing is paid.
        ObjectNode pos98 = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(pos98, "2026-11-11", "98", 20000);
        JsonNode denied98 = AdjSupport.adjudicate(AdjSupport.planDir(), pos98);
        JsonNode line98 = AdjSupport.lineResult(denied98, 1);
        JsonNode denial = AdjSupport.adjustment(line98, "PLAN-130");
        assertNotNull(denial, "ADJ-2 No: POS 98 is not in pos_rate_class.csv, so the line is denied with PLAN-130");
        assertEquals("ADJ-2", denial.path("law").asText(),
                "ADJ-2 No: the denial of POS 98 names law ADJ-2");
        assertEquals(0L, line98.path("paid_cents").asLong(),
                "ADJ-2 No: a line with no price for its place of service pays nothing");
    }
}
