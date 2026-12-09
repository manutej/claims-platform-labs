package lab.claims.edits;

import java.nio.file.Path;
import java.time.LocalDate;
import java.util.List;
import java.util.Set;
import lab.claims.contract.ClaimRecord.Line;

/** The procedure-to-procedure pairs (ptp_pairs.csv) and the bypass modifiers (bypass_modifiers.csv). */
public final class PtpTable {
    /** One row of ptp_pairs.csv. {@code deletion} is null while the pair has no deletion date. */
    public record Pair(String column1, String column2, LocalDate effective, LocalDate deletion, int indicator) {
        /** EDT-1: active when effective_date &lt;= DOS and (no deletion_date or DOS &lt;= deletion_date). */
        boolean activeOn(LocalDate dos) {
            return !effective.isAfter(dos) && (deletion == null || !dos.isAfter(deletion));
        }

        /** EDT-2: only indicator 1 lets a modifier lift the denial (0 never, 9 grants nothing). */
        boolean allowsBypass() {
            return indicator == 1;
        }
    }

    private final List<Pair> pairs;
    private final Set<String> bypassModifiers;

    private PtpTable(List<Pair> pairs, Set<String> bypassModifiers) {
        this.pairs = pairs;
        this.bypassModifiers = bypassModifiers;
    }

    public static PtpTable load(Path planDir) {
        List<Pair> pairs = PlanCsv.rows(planDir.resolve("ptp_pairs.csv")).stream()
                .map(c -> new Pair(c[0], c[1], LocalDate.parse(c[2]),
                        c[3].isEmpty() ? null : LocalDate.parse(c[3]), Integer.parseInt(c[4])))
                .toList();
        Set<String> modifiers = Set.copyOf(PlanCsv.rows(planDir.resolve("bypass_modifiers.csv")).stream()
                .map(c -> c[0]).toList());
        return new PtpTable(pairs, modifiers);
    }

    /** EDT-1: the pairs whose column two is {@code code} and that are active on the date of service (G-1). */
    List<Pair> activeWithColumnTwo(String code, LocalDate dos) {
        return pairs.stream().filter(p -> p.column2().equals(code) && p.activeOn(dos)).toList();
    }

    /** EDT-2: a modifier counts only if it is in bypass_modifiers.csv ({@code RT} is not). */
    boolean carriesBypassModifier(Line line) {
        return line.modifiers().stream().anyMatch(bypassModifiers::contains);
    }
}
