package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.junit.jupiter.api.Test;

class Adj3BenefitsTest {
    // ADJ-3 Law (spec/ONTOLOGY.md, as amended by R-19 to R-22): for a payable line, deductible remaining is taken from
    // the allowed amount, then coinsurance Money.pct(rest, coinsurance_bps); the plan pays what is left. The benefit
    // row is (member plan_id, network of the RENDERING NPI in providers.jsonl; no row is out). Deductible remaining
    // starts at max(0, deductible_cents - deductible_met_cents) and is used up line by line within one claim.
    // Deductible taken is MEMB-201 and coinsurance MEMB-202, both law ADJ-3. billed - allowed is a PLAN adjustment
    // under law ADJ-2 with reason PLAN-145 (R-19). No zero-amount adjustments (R-20, G-6).
    //
    // Data: data/plan/benefits.csv:3 (QF-STANDARD in: deductible 50000, 2000 bps), :4 (QF-STANDARD out: 100000, 3500 bps),
    // data/plan/benefits.csv QF-PLUS rows (in 25000/1000, out 50000/3000).
    // data/plan/providers.jsonl: 1900000010 in, 1900000044 out.
    // data/plan/members.jsonl:10 ZZM000000010 (QF-STANDARD, met 50000); :17 ZZM000000017 (QF-STANDARD, met 100000);
    // :9 ZZM000000009 (QF-PLUS, met 25000).
    // Money.pct(cents, bps) is cents * bps / 10000 rounded half up (G-2).

    @Test
    void memberShareIsMembGroupOnly() throws Exception {
        // ADJ-3 Yes: billed 20000, allowed 18500 (ADJ-2: min(20000, 18500)), deductible met, 2000 bps:
        //   PLAN-145 1500 (law ADJ-2), MEMB-202 3700 (law ADJ-3; 18500 * 2000 / 10000 = 3700, exact), paid 14800.
        // Base: contracts/examples/edited-claim.01.json, member ZZM000000010, NPIs 1900000010 (in).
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
        assertEquals("ADJ-2", plan145.path("law").asText(), "R-19: PLAN-145 carries law ADJ-2");

        JsonNode membership = AdjSupport.adjustment(line, "MEMB-202");
        assertNotNull(membership, "ADJ-3 Yes: coinsurance is a MEMB adjustment with reason MEMB-202");
        assertEquals("MEMB", membership.path("group").asText(), "ADJ-3 Yes: MEMB-202 is a MEMB group adjustment");
        assertEquals("ADJ-3", membership.path("law").asText(), "ADJ-3 Yes: MEMB-202 carries law ADJ-3");
        assertEquals(3700L, membership.path("amount_cents").asLong(), "ADJ-3 Yes: MEMB-202 is 3700");

        // ADJ-3 No: "member responsibility reported as billed - paid = 5200" (20000 - 14800). Member responsibility is
        // the MEMB total only, so it must be 3700 and not 5200.
        assertEquals(3700L, AdjSupport.groupTotal(line, "MEMB"),
                "ADJ-3 No: member responsibility is the MEMB total 3700, not billed - paid = 5200");

        // R-20 golden case: billed 18500 equals allowed 18500, so there is no PLAN-145 entry at all, and the line has
        // exactly one adjustment, the coinsurance MEMB-202 3700 (contracts/examples/adjudicated-claim.01.json).
        ObjectNode golden = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(golden, "2026-11-11", "11", 18500);
        JsonNode goldenLine = AdjSupport.lineResult(AdjSupport.adjudicate(AdjSupport.planDir(), golden), 1);
        assertNull(AdjSupport.adjustment(goldenLine, "PLAN-145"),
                "ADJ-3 Yes (R-20): billed 18500 equals allowed 18500, so there is no PLAN-145 entry");
        assertEquals(1, goldenLine.path("adjustments").size(),
                "R-20: the golden line has exactly one adjustment, zero-amount entries are omitted");
        assertEquals(3700L, AdjSupport.adjustment(goldenLine, "MEMB-202").path("amount_cents").asLong(),
                "ADJ-3 Yes (R-20): the golden line's only adjustment is MEMB-202 3700");
    }

    @Test
    void g2HalfCentWitnessRoundsHalfUp() throws Exception {
        // G-2 Yes: 350 cents at 3500 bps gives 123. Derived by hand: 350 * 3500 = 1225000; divided by 10000 is 122.5;
        // rounded half up that is 123. This is the coinsurance Money.pct must produce inside ADJ-3.
        // Set-up: out-of-network QF-STANDARD (benefits.csv:4): 3500 bps, deductible 100000. Real member ZZM000000017
        // (members.jsonl:17) has deductible_met_cents 100000, so remaining is 0 (R-22). Billing and rendering NPI are both
        // 1900000044 (out), so the network does not depend on R-21 (both NPIs agree).
        // Allowed is min(350, 18500) = 350 (ADJ-2 fee, data/plan/fee_schedule.csv:67). Plan pays 350 - 123 = 227.
        ObjectNode claim = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(claim, "2026-11-11", "11", 350);
        AdjSupport.setMember(claim, "ZZM000000017", "2003-05-05");
        AdjSupport.setNpis(claim, "1900000044", "1900000044");
        JsonNode line = AdjSupport.lineResult(AdjSupport.adjudicate(AdjSupport.planDir(), claim), 1);

        assertEquals(350L, line.path("allowed_cents").asLong(), "G-2 witness: allowed is min(350, 18500) = 350");
        assertEquals(123L, AdjSupport.groupTotal(line, "MEMB"),
                "G-2 Yes: 350 cents at 3500 bps is 123 (122.5 rounds half up); ADJ-3 uses Money.pct for coinsurance");
        assertEquals(227L, line.path("paid_cents").asLong(),
                "ADJ-3: the plan pays allowed 350 minus coinsurance 123 = 227");
    }

    @Test
    void networkComesFromTheRenderingNpi() throws Exception {
        // R-21: the network is the RENDERING NPI's row in providers.jsonl. Base edited-claim.01, real plan directory,
        // member ZZM000000017 (QF-STANDARD, met 100000), one line billed 350 at POS 11, DOS 2026-11-11.
        // Billing 1900000010 (in), rendering 1900000044 (out): out row, 3500 bps, 350 * 3500 / 10000 = 122.5 -> 123.
        ObjectNode renderingOut = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(renderingOut, "2026-11-11", "11", 350);
        AdjSupport.setMember(renderingOut, "ZZM000000017", "2003-05-05");
        AdjSupport.setNpis(renderingOut, "1900000010", "1900000044");
        JsonNode outLine = AdjSupport.lineResult(AdjSupport.adjudicate(AdjSupport.planDir(), renderingOut), 1);
        assertEquals(123L, AdjSupport.groupTotal(outLine, "MEMB"),
                "R-21: rendering 1900000044 is out of network, so the 3500 bps row applies and the MEMB total is 123");

        // Billing 1900000044 (out), rendering 1900000010 (in): in row, 2000 bps, 350 * 2000 / 10000 = 70 exactly.
        ObjectNode renderingIn = AdjSupport.example("edited-claim.01");
        AdjSupport.setLine(renderingIn, "2026-11-11", "11", 350);
        AdjSupport.setMember(renderingIn, "ZZM000000017", "2003-05-05");
        AdjSupport.setNpis(renderingIn, "1900000044", "1900000010");
        JsonNode inLine = AdjSupport.lineResult(AdjSupport.adjudicate(AdjSupport.planDir(), renderingIn), 1);
        assertEquals(70L, AdjSupport.groupTotal(inLine, "MEMB"),
                "R-21: rendering 1900000010 is in network, so the 2000 bps row applies and the MEMB total is 70");
    }

    @Test
    void deductibleIsUsedUpAcrossTheLinesOfOneClaim() throws Exception {
        // R-22: member ZZM000000009 (dob 1961-05-02), QF-PLUS, deductible_met 25000. Billing and rendering 1900000044
        // (out): QF-PLUS out row is deductible 50000 and 3000 bps, so 25000 remains. Two ZZ120 lines at POS 11,
        // DOS 2026-11-11, billed 18500 each (fee 18500, so allowed 18500 each). Both lines pass in edits.
        ObjectNode claim = AdjSupport.example("edited-claim.01");
        AdjSupport.setMember(claim, "ZZM000000009", "1961-05-02");
        AdjSupport.setNpis(claim, "1900000044", "1900000044");
        AdjSupport.setLine(claim, "2026-11-11", "11", 18500);

        ArrayNode lines = claim.withArray("lines");
        ObjectNode second = (ObjectNode) lines.get(0).deepCopy();
        second.put("line", 2);
        lines.add(second);
        ArrayNode edits = claim.with("edits").withArray("lines");
        ObjectNode secondEdit = (ObjectNode) edits.get(0).deepCopy();
        secondEdit.put("line", 2);
        edits.add(secondEdit);

        JsonNode out = AdjSupport.adjudicate(AdjSupport.planDir(), claim);

        // Line 1 (R-22): deductible remaining 25000 covers the whole allowed 18500 with 6500 left; MEMB-201 18500,
        // no coinsurance, paid 0.
        JsonNode line1 = AdjSupport.lineResult(out, 1);
        JsonNode deductible1 = AdjSupport.adjustment(line1, "MEMB-201");
        assertNotNull(deductible1, "R-22: line 1 takes deductible, so it carries MEMB-201");
        assertEquals(18500L, deductible1.path("amount_cents").asLong(),
                "R-22 line 1: MEMB-201 is 18500 (the whole allowed amount, since 25000 remains)");
        assertEquals("ADJ-3", deductible1.path("law").asText(), "R-22: MEMB-201 carries law ADJ-3");
        assertNull(AdjSupport.adjustment(line1, "MEMB-202"), "R-22 line 1: no coinsurance when the deductible takes it all");
        assertEquals(0L, line1.path("paid_cents").asLong(), "R-22 line 1: nothing is paid");

        // Line 2 (R-22): remaining 6500 is used up on this line; the rest is 12000; coinsurance at 3000 bps is 3600
        // (12000 * 3000 / 10000 = 3600 exact); paid 18500 - 6500 - 3600 = 8400.
        JsonNode line2 = AdjSupport.lineResult(out, 2);
        assertEquals(6500L, AdjSupport.adjustment(line2, "MEMB-201").path("amount_cents").asLong(),
                "R-22 line 2: MEMB-201 is the 6500 remaining after line 1");
        assertEquals(3600L, AdjSupport.adjustment(line2, "MEMB-202").path("amount_cents").asLong(),
                "R-22 line 2: MEMB-202 is 3600 (12000 at 3000 bps)");
        assertEquals(8400L, line2.path("paid_cents").asLong(), "R-22 line 2: paid is 8400");
    }
}
