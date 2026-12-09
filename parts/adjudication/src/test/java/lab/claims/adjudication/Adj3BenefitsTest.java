package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;

class Adj3BenefitsTest {
    // ADJ-3 Law: for a payable line, deductible remaining is taken from the allowed amount, then coinsurance
    // Money.pct(rest, coinsurance_bps); the plan pays what is left. billed - allowed is a PLAN group adjustment.
    // Member responsibility is the sum of MEMB group adjustments and nothing else.
    // Benefit rows: data/plan/benefits.csv:3 (QF-STANDARD in: deductible 50000, 2000 bps),
    // :4 (QF-STANDARD out: deductible 100000, 3500 bps).
    // Member deductible met: data/plan/members.jsonl:10 (ZZM000000010, deductible_met_cents 50000).
    // Network: data/plan/providers.jsonl (1900000010 in; 1900000044 out).
    // Money.pct(cents, bps) is cents * bps / 10000 rounded half up in integer arithmetic (G-2, libs/contract-java).
    // Reason codes: data/plan/reason_codes.csv PLAN-145 "Billed above the fee schedule", MEMB-202 "Member coinsurance".

    @Test
    void memberShareIsMembGroupOnly() throws Exception {
        // ADJ-3 Yes: billed 20000, allowed 18500 (ADJ-2: min(20000, 18500)), deductible met, 2000 bps:
        //   PLAN-145 1500 (billed - allowed), MEMB-202 3700 (18500 * 2000 / 10000 = 3700, exact), paid 14800.
        ObjectNode claim = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(claim, "2026-11-11", "11", 20000);
        JsonNode out = AdjSupport.adjudicate(AdjSupport.planDir(), claim);
        JsonNode line = AdjSupport.lineResult(out, 1);

        assertEquals(18500L, line.path("allowed_cents").asLong(), "ADJ-3 Yes: allowed is 18500 from ADJ-2");
        assertEquals(14800L, line.path("paid_cents").asLong(), "ADJ-3 Yes: the plan pays 14800");

        JsonNode plan145 = AdjSupport.adjustment(line, "PLAN-145");
        assertNotNull(plan145, "ADJ-3 Yes: billed above allowed is a PLAN adjustment with reason PLAN-145");
        assertEquals("PLAN", plan145.path("group").asText(), "ADJ-3 Yes: PLAN-145 is a PLAN group adjustment");
        assertEquals(1500L, plan145.path("amount_cents").asLong(), "ADJ-3 Yes: PLAN-145 is 1500");

        JsonNode membership = AdjSupport.adjustment(line, "MEMB-202");
        assertNotNull(membership, "ADJ-3 Yes: coinsurance is a MEMB adjustment with reason MEMB-202");
        assertEquals("MEMB", membership.path("group").asText(), "ADJ-3 Yes: MEMB-202 is a MEMB group adjustment");
        assertEquals("ADJ-3", membership.path("law").asText(), "ADJ-3 Yes: MEMB-202 carries law ADJ-3");
        assertEquals(3700L, membership.path("amount_cents").asLong(), "ADJ-3 Yes: MEMB-202 is 3700");

        // ADJ-3 No: "member responsibility reported as billed - paid = 5200" (20000 - 14800). Member responsibility is
        // the MEMB total only, so it must be 3700 and not 5200.
        assertEquals(3700L, AdjSupport.groupTotal(line, "MEMB"),
                "ADJ-3 No: member responsibility is the MEMB total 3700, not billed - paid = 5200");
    }

    @Test
    void g2HalfCentWitnessRoundsHalfUp() throws Exception {
        // G-2 Yes: 350 cents at 3500 bps gives 123. Derivation by hand: 350 * 3500 = 1225000; divided by 10000 is
        // 122.5; rounded half up that is 123. This is the coinsurance Money.pct must produce inside ADJ-3.
        // Set-up (data/plan/benefits.csv:4): out-of-network QF-STANDARD, 3500 bps, deductible 100000. A hand-written
        // member, ZZM000000041 (absent from members.jsonl; IDs run 001 to 040), has deductible_met_cents 100000, so
        // the deductible is met. Billing and rendering NPI are both out of network (1900000044, providers.jsonl), so
        // the benefit row does not depend on the open billing-versus-rendering question (DATA.md 7.11 item 1).
        // Allowed is min(350, 18500 * 1) = 350 (ADJ-2 fee, fee_schedule.csv:67). Plan pays 350 - 123 = 227.
        String members = AdjSupport.realMembers()
                + "{\"member_id\":\"ZZM000000041\",\"dob\":\"1960-05-05\",\"plan_id\":\"QF-STANDARD\","
                + "\"coverage_start\":\"2025-01-01\",\"coverage_end\":null,\"date_of_death\":null,"
                + "\"deductible_met_cents\":100000,\"sex\":\"F\"}\n";
        Path plan = AdjSupport.tempPlan(members);

        ObjectNode claim = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(claim, "2026-11-11", "11", 350);
        AdjSupport.setMember(claim, "ZZM000000041", "1960-05-05");
        AdjSupport.setNetworkNpi(claim, "1900000044");
        JsonNode out = AdjSupport.adjudicate(plan, claim);
        JsonNode line = AdjSupport.lineResult(out, 1);

        assertEquals(350L, line.path("allowed_cents").asLong(), "G-2 witness: allowed is min(350, 18500) = 350");
        assertEquals(123L, AdjSupport.groupTotal(line, "MEMB"),
                "G-2 Yes: 350 cents at 3500 bps is 123 (122.5 rounds half up); ADJ-3 uses Money.pct for coinsurance");
        assertEquals(227L, line.path("paid_cents").asLong(),
                "ADJ-3: the plan pays allowed 350 minus coinsurance 123 = 227");
    }
}
