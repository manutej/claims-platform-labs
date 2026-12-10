package lab.claims.edits;

import static lab.claims.edits.EditsSeam.assertDeny;
import static lab.claims.edits.EditsSeam.assertPass;
import static lab.claims.edits.EditsSeam.codedClaim;
import static lab.claims.edits.EditsSeam.edit;
import static lab.claims.edits.EditsSeam.example;
import static lab.claims.edits.EditsSeam.line;

import com.fasterxml.jackson.databind.JsonNode;
import org.junit.jupiter.api.Test;

/**
 * EDT-3: a unit limit of zero is a limit, and date-of-service limits sum across lines.
 * Limits: data/plan/unit_limits.csv (ZZ100 line 3 indicator 1; ZZ102 line 5 indicator 2; ZZ310 line 21 limit 6
 * indicator 3; ZZ900 line 22 limit 0 indicator 1). ZZ120 has no row. Reason: data/plan/reason_codes.csv line 11
 * (PLAN-112 "Units over the limit", law EDT-3).
 */
class Edt3MueTest {

    /**
     * EDT-3 Yes: ZZ310 (limit 6, indicator 3), lines of 2 and 4 units on one DOS: both pass (sum 6 does not exceed 6).
     * EDT-3 No: ZZ310 on three lines of 4, 4 and 4 units on one DOS: all three denied with EDT-3 (reason PLAN-112).
     * EDT-3 No, zero limit: ZZ900 (limit 0), 1 unit: denied with EDT-3.
     */
    @Test
    void zeroIsALimitAndDateOfServiceLimitsSum() {
        JsonNode yes = edit(codedClaim("CLM-2026-000301",
                line("2026-11-06", "ZZ310", 2), line("2026-11-06", "ZZ310", 4)));
        assertPass(yes, 1);
        assertPass(yes, 2);

        JsonNode no = edit(codedClaim("CLM-2026-000302",
                line("2026-11-06", "ZZ310", 4), line("2026-11-06", "ZZ310", 4), line("2026-11-06", "ZZ310", 4)));
        assertDeny(no, 1, "EDT-3", "PLAN-112");
        assertDeny(no, 2, "EDT-3", "PLAN-112");
        assertDeny(no, 3, "EDT-3", "PLAN-112");

        JsonNode zero = edit(codedClaim("CLM-2026-000303", line("2026-06-01", "ZZ900", 1)));
        assertDeny(zero, 1, "EDT-3", "PLAN-112");
    }

    /**
     * EDT-3 No, from contracts/examples/coded-claim.02.json: two ZZ310 lines of 4 and 3 units on DOS 2026-11-06 sum to 7,
     * above the limit of 6, so both lines are denied with EDT-3 (reason PLAN-112).
     */
    @Test
    void exampleClaimWithSevenUnitsIsDeniedOnBothLines() {
        JsonNode edited = edit(example("coded-claim.02.json"));
        assertDeny(edited, 1, "EDT-3", "PLAN-112");
        assertDeny(edited, 2, "EDT-3", "PLAN-112");
    }

    /** EDT-3 Law: "exceeds the limit". Six units on one ZZ310 line equal the limit and pass. */
    @Test
    void unitsEqualToTheLimitPass() {
        JsonNode edited = edit(codedClaim("CLM-2026-000304", line("2026-11-06", "ZZ310", 6)));
        assertPass(edited, 1);
    }

    /** EDT-3 Law: units are summed "for the same member, code and DOS". Four units on 2026-11-06 and four on 2026-11-07 do not sum. */
    @Test
    void sameCodeOnDifferentDatesIsNotSummed() {
        JsonNode edited = edit(codedClaim("CLM-2026-000305",
                line("2026-11-06", "ZZ310", 4), line("2026-11-07", "ZZ310", 4)));
        assertPass(edited, 1);
        assertPass(edited, 2);
    }

    /**
     * EDT-3 Law: indicator 1 judges each line alone (plan rule). ZZ100 (limit 1) on two lines of 1 unit each: both pass.
     * One line of 2 units exceeds 1 and is denied with PLAN-112.
     */
    @Test
    void indicatorOneJudgesEachLineAlone() {
        JsonNode alone = edit(codedClaim("CLM-2026-000306",
                line("2026-11-06", "ZZ100", 1), line("2026-11-06", "ZZ100", 1)));
        assertPass(alone, 1);
        assertPass(alone, 2);

        JsonNode over = edit(codedClaim("CLM-2026-000307", line("2026-11-06", "ZZ100", 2)));
        assertDeny(over, 1, "EDT-3", "PLAN-112");
    }

    /**
     * EDT-3 Law: indicators 2 and 3 both sum. ZZ102 (limit 3, indicator 2) on two lines of 2 units: sum 4 exceeds 3,
     * both lines denied with PLAN-112.
     */
    @Test
    void indicatorTwoSumsLikeIndicatorThree() {
        JsonNode edited = edit(codedClaim("CLM-2026-000308",
                line("2026-11-06", "ZZ102", 2), line("2026-11-06", "ZZ102", 2)));
        assertDeny(edited, 1, "EDT-3", "PLAN-112");
        assertDeny(edited, 2, "EDT-3", "PLAN-112");
    }

    /**
     * EDT-3 Law: "limitFor(code, dos) returns no limit only when the code has no row". ZZ120 has no row in unit_limits.csv,
     * so 50 units pass.
     */
    @Test
    void codeWithoutRowHasNoLimit() {
        JsonNode edited = edit(codedClaim("CLM-2026-000309", line("2026-11-06", "ZZ120", 50)));
        assertPass(edited, 1);
    }
}
