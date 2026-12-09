package lab.claims.edits;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import lab.claims.contract.ClaimRecord.EditLine;
import lab.claims.contract.ClaimRecord.Line;

/** EDT-1 and EDT-2: the pair edit. Looks at the lines of one claim only (R-17, G-5). */
public final class PtpEdit {
    static final String EDT1 = "EDT-1";
    static final String EDT1_REASON = "PLAN-110";
    static final String EDT2 = "EDT-2";
    static final String EDT2_REASON = "PLAN-111";

    private PtpEdit() {}

    /**
     * EDT-1 and EDT-2: the denial for {@code second} when it is column two of an active pair whose column one is billed
     * on the same DOS, or empty. Column one counts as billed even when another edit denies it (R-35).
     */
    public static Optional<EditLine> judge(Line second, List<Line> claim, PtpTable table) {
        List<Boolean> standing = standingDenials(second, claim, table);
        if (standing.isEmpty()) {
            return Optional.empty();
        }
        return Optional.of(denial(second.line(), standing.contains(true)));
    }

    /**
     * EDT-1: one entry per billed column-one partner of an active pair that still denies {@code second}; the entry says
     * whether a bypass modifier was tried (EDT-2 labels that case).
     */
    private static List<Boolean> standingDenials(Line second, List<Line> claim, PtpTable table) {
        LocalDate dos = LocalDate.parse(second.dos());
        List<Boolean> standing = new ArrayList<>();
        for (PtpTable.Pair pair : table.activeWithColumnTwo(second.procedure(), dos)) {
            for (Line first : claim) {
                if (first.procedure().equals(pair.column1()) && first.dos().equals(second.dos())) {
                    boolean tried = table.carriesBypassModifier(first) || table.carriesBypassModifier(second);
                    if (!bypassLifts(pair, tried)) {
                        standing.add(tried);
                    }
                }
            }
        }
        return standing;
    }

    /** EDT-2: a column-two denial is lifted only when the pair's indicator is 1 and a bypass modifier is present. */
    static boolean bypassLifts(PtpTable.Pair pair, boolean bypassModifierPresent) {
        return pair.allowsBypass() && bypassModifierPresent;
    }

    /** EDT-2: a standing denial is {@code EDT-2/PLAN-111} when a bypass modifier was tried, else {@code EDT-1/PLAN-110}. */
    static EditLine denial(int line, boolean bypassModifierTried) {
        return bypassModifierTried
                ? new EditLine(line, "deny", EDT2, EDT2_REASON)
                : new EditLine(line, "deny", EDT1, EDT1_REASON);
    }
}
