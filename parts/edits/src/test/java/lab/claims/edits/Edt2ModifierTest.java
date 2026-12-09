package lab.claims.edits;

import static lab.claims.edits.EditsSeam.assertDeny;
import static lab.claims.edits.EditsSeam.assertPass;
import static lab.claims.edits.EditsSeam.codedClaim;
import static lab.claims.edits.EditsSeam.edit;
import static lab.claims.edits.EditsSeam.line;

import com.fasterxml.jackson.databind.JsonNode;
import org.junit.jupiter.api.Test;

/**
 * EDT-2: a modifier bypasses a pair only when the pair allows it (indicator 1) and the modifier is in the bypass list.
 * Pairs: data/plan/ptp_pairs.csv (ZZ120/ZZ121 indicator 0 line 3, ZZ140/ZZ141 indicator 1 line 5, ZZ150/ZZ151 indicator 9
 * line 6). Bypass list: data/plan/bypass_modifiers.csv (XE line 3, XP line 4, XS line 5, XU line 6).
 */
class Edt2ModifierTest {

    /**
     * EDT-2 Yes: pair (ZZ140, ZZ141, indicator 1), ZZ141 billed with XS: both lines pass.
     * EDT-2 No: pair (ZZ120, ZZ121, indicator 0), ZZ121 billed with XS: still denied with EDT-2, PLAN-111 (WAVE2-RULINGS.md
     * R-16; ONTOLOGY EDT-2 No).
     * Column-one modifier: pair (ZZ120, ZZ121), ZZ120 billed with XS, ZZ121 with no modifier, DOS 2026-11-11: line 1
     * passes, line 2 is EDT-2, PLAN-111 (R-16: either line carrying a bypass modifier labels the denial EDT-2).
     */
    @Test
    void bypassRequiresIndicatorOne() {
        JsonNode bypassed = edit(codedClaim("CLM-2026-000201",
                line("2026-11-11", "ZZ140", 1), line("2026-11-11", "ZZ141", 1, "XS")));
        assertPass(bypassed, 1);
        assertPass(bypassed, 2);

        JsonNode indicatorZero = edit(codedClaim("CLM-2026-000202",
                line("2026-11-11", "ZZ120", 1), line("2026-11-11", "ZZ121", 1, "XS")));
        assertPass(indicatorZero, 1);
        assertDeny(indicatorZero, 2, "EDT-2", "PLAN-111");

        JsonNode columnOne = edit(codedClaim("CLM-2026-000207",
                line("2026-11-11", "ZZ120", 1, "XS"), line("2026-11-11", "ZZ121", 1)));
        assertPass(columnOne, 1);
        assertDeny(columnOne, 2, "EDT-2", "PLAN-111");
    }

    /**
     * EDT-2 Law: "either line carries a modifier" (Why: since July 2019 the modifier may sit on either code). XS on
     * column one of the indicator-1 pair (ZZ140) still bypasses the denial of ZZ141.
     */
    @Test
    void modifierOnEitherLineBypasses() {
        JsonNode edited = edit(codedClaim("CLM-2026-000203",
                line("2026-11-11", "ZZ140", 1, "XS"), line("2026-11-11", "ZZ141", 1)));
        assertPass(edited, 1);
        assertPass(edited, 2);
    }

    /**
     * EDT-2 Law: only the four modifiers in bypass_modifiers.csv lift a denial. RT is not in the list, so it is not a
     * bypass modifier (WAVE2-RULINGS.md R-16) and ZZ141 stays denied with EDT-1, PLAN-110.
     */
    @Test
    void modifierOutsideTheListDoesNotBypass() {
        JsonNode edited = edit(codedClaim("CLM-2026-000204",
                line("2026-11-11", "ZZ140", 1), line("2026-11-11", "ZZ141", 1, "RT")));
        assertPass(edited, 1);
        assertDeny(edited, 2, "EDT-1", "PLAN-110");
    }

    /**
     * EDT-2 Law: "Indicator 9 grants nothing". Pair (ZZ150, ZZ151) is active on 2025-10-01 (row 6), XU on ZZ151 does not
     * lift the denial of ZZ151. ONTOLOGY EDT-2 No (indicator 9, XU on ZZ151, 2025-10-01): denied with EDT-2, PLAN-111
     * (WAVE2-RULINGS.md R-16).
     */
    @Test
    void indicatorNineGrantsNothing() {
        JsonNode edited = edit(codedClaim("CLM-2025-000205",
                line("2025-10-01", "ZZ150", 1), line("2025-10-01", "ZZ151", 1, "XU")));
        assertPass(edited, 1);
        assertDeny(edited, 2, "EDT-2", "PLAN-111");
    }

    /**
     * DATA.md §7.3: XU on ZZ150 with ZZ151 on 2025-10-01 is the active day; the day after, no pair is active, so
     * both lines are clean. Pair row: data/plan/ptp_pairs.csv line 6.
     */
    @Test
    void bypassIsIrrelevantWhenNoPairIsActive() {
        JsonNode edited = edit(codedClaim("CLM-2025-000206",
                line("2025-10-02", "ZZ150", 1, "XU"), line("2025-10-02", "ZZ151", 1)));
        assertPass(edited, 1);
        assertPass(edited, 2);
    }
}
