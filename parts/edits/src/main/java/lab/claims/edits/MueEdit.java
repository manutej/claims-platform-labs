package lab.claims.edits;

import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import java.util.OptionalInt;
import lab.claims.contract.ClaimRecord.EditLine;
import lab.claims.contract.ClaimRecord.Line;

/** EDT-3: the unit-limit edit. Looks at the lines of one claim only (R-17, G-5). */
public final class MueEdit {
    static final String LAW = "EDT-3";
    static final String REASON = "PLAN-112";

    private MueEdit() {}

    /** EDT-3: the denial for {@code line} when its units (or the summed units) exceed the limit, or empty. */
    public static Optional<EditLine> judge(Line line, List<Line> claim, MueTable table) {
        OptionalInt limit = table.limitFor(line.procedure(), LocalDate.parse(line.dos()));
        if (limit.isEmpty() || unitsToJudge(line, claim, table) <= limit.getAsInt()) {
            return Optional.empty();
        }
        return Optional.of(new EditLine(line.line(), "deny", LAW, REASON));
    }

    /** EDT-3: summed over every line of the claim with the same code and DOS (denied or not), else the line alone. */
    static long unitsToJudge(Line line, List<Line> claim, MueTable table) {
        if (!table.sumsAcrossLines(line.procedure())) {
            return line.units();
        }
        return claim.stream()
                .filter(l -> l.procedure().equals(line.procedure()) && l.dos().equals(line.dos()))
                .mapToLong(Line::units)
                .sum();
    }
}
