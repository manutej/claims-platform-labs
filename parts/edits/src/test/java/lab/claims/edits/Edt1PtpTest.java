package lab.claims.edits;

import static lab.claims.edits.EditsSeam.assertDeny;
import static lab.claims.edits.EditsSeam.assertPass;
import static lab.claims.edits.EditsSeam.codedClaim;
import static lab.claims.edits.EditsSeam.edit;
import static lab.claims.edits.EditsSeam.line;

import com.fasterxml.jackson.databind.JsonNode;
import org.junit.jupiter.api.Test;

/**
 * EDT-1: in an active pair, column two is denied and column one is paid.
 * Pair rows: data/plan/ptp_pairs.csv (ZZ120/ZZ121 line 3, ZZ130/ZZ131 line 4, ZZ150/ZZ151 line 6).
 * Reason codes: data/plan/reason_codes.csv line 9 (PLAN-110 "Service bundled into another line", law EDT-1).
 */
class Edt1PtpTest {

    /**
     * EDT-1 Yes: pair (ZZ120, ZZ121, effective 2025-10-01): ZZ121 denied, ZZ120 passes. Reason PLAN-110 as in S-3's Yes
     * example. EDT-1 No, first half: denying ZZ120 is wrong, so line 1 must pass. EDT-1 No, second half: pair
     * (ZZ130, ZZ131) deleted 2026-06-30, ZZ131 on DOS 2026-07-01 is not denied.
     */
    @Test
    void columnTwoDeniedOnlyWhileActive() {
        JsonNode active = edit(codedClaim("CLM-2026-000101",
                line("2026-11-11", "ZZ120", 1), line("2026-11-11", "ZZ121", 1)));
        assertPass(active, 1);
        assertDeny(active, 2, "EDT-1", "PLAN-110");

        JsonNode deleted = edit(codedClaim("CLM-2026-000102",
                line("2026-07-01", "ZZ130", 1), line("2026-07-01", "ZZ131", 1)));
        assertPass(deleted, 1);
        assertPass(deleted, 2);
    }

    /** EDT-1 Law: DOS <= deletion_date, so the last day of ZZ130/ZZ131 (deleted 2026-06-30) still denies ZZ131. */
    @Test
    void deletionDateItselfIsStillActive() {
        JsonNode edited = edit(codedClaim("CLM-2026-000103",
                line("2026-06-30", "ZZ130", 1), line("2026-06-30", "ZZ131", 1)));
        assertPass(edited, 1);
        assertDeny(edited, 2, "EDT-1", "PLAN-110");
    }

    /**
     * EDT-1 Law: effective_date <= DOS <= deletion_date. Pair (ZZ150, ZZ151) is effective and deleted 2025-10-01 (row 6),
     * so it is active on that one day only; ZZ151 is denied on 2025-10-01 and both pass on 2025-10-02.
     */
    @Test
    void pairIsActiveOnlyOnItsOneDay() {
        JsonNode activeDay = edit(codedClaim("CLM-2025-000104",
                line("2025-10-01", "ZZ150", 1), line("2025-10-01", "ZZ151", 1)));
        assertPass(activeDay, 1);
        assertDeny(activeDay, 2, "EDT-1", "PLAN-110");

        JsonNode nextDay = edit(codedClaim("CLM-2025-000105",
                line("2025-10-02", "ZZ150", 1), line("2025-10-02", "ZZ151", 1)));
        assertPass(nextDay, 1);
        assertPass(nextDay, 2);
    }

    /** EDT-1 Law: "when both codes of a pair are billed". Column two alone is not denied. */
    @Test
    void columnTwoBilledAloneIsNotDenied() {
        JsonNode edited = edit(codedClaim("CLM-2026-000106", line("2026-11-11", "ZZ121", 1)));
        assertPass(edited, 1);
    }

    /** EDT-1 Law: the denial falls on column two whatever the order of the lines; output order equals input order (G-5). */
    @Test
    void denialFollowsColumnTwoWhateverTheLineOrder() {
        JsonNode edited = edit(codedClaim("CLM-2026-000107",
                line("2026-11-11", "ZZ121", 1), line("2026-11-11", "ZZ120", 1)));
        assertDeny(edited, 1, "EDT-1", "PLAN-110");
        assertPass(edited, 2);
    }

    /**
     * WAVE2-RULINGS.md R-35: EDT-1 and EDT-2 are judged before EDT-3. Line 2 is ZZ101 with 3 units: over its limit of 2
     * (unit_limits.csv line 4), and column two of the indicator-0 pair (ZZ100, ZZ101) (ptp_pairs.csv line 7). The pair
     * denial wins: line 2 is EDT-1, PLAN-110, not EDT-3. Line 1 (ZZ100, 1 unit, limit 1) is column one and passes.
     */
    @Test
    void pairDenialIsJudgedBeforeTheUnitLimit() {
        JsonNode edited = edit(codedClaim("CLM-2026-000108",
                line("2026-11-11", "ZZ100", 1), line("2026-11-11", "ZZ101", 3)));
        assertPass(edited, 1);
        assertDeny(edited, 2, "EDT-1", "PLAN-110");
    }

    /**
     * WAVE2-RULINGS.md R-35: "the column-one line counts as billed even when another edit denies it". Pairs
     * (ZZ100, ZZ101) indicator 0 (ptp_pairs.csv line 7) and (ZZ101, ZZ102) indicator 1 (ptp_pairs.csv line 8), all
     * effective 2025-10-01 with no deletion. ZZ100 passes. ZZ101 is denied by the first pair and still counts as billed,
     * so ZZ102 (line 3) is denied by the second pair. Both denials are EDT-1, PLAN-110 (no modifiers).
     */
    @Test
    void chainedPairsDenyEachColumnTwo() {
        JsonNode edited = edit(codedClaim("CLM-2026-000109",
                line("2026-11-11", "ZZ100", 1), line("2026-11-11", "ZZ101", 1), line("2026-11-11", "ZZ102", 1)));
        assertPass(edited, 1);
        assertDeny(edited, 2, "EDT-1", "PLAN-110");
        assertDeny(edited, 3, "EDT-1", "PLAN-110");
    }
}
