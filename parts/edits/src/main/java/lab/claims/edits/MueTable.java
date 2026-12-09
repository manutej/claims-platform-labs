package lab.claims.edits;

import java.nio.file.Path;
import java.time.LocalDate;
import java.util.HashMap;
import java.util.Map;
import java.util.OptionalInt;

/** The unit limits (unit_limits.csv): a limit and an adjudication indicator per procedure code. */
public final class MueTable {
    private record Row(int limit, int indicator) {}

    private final Map<String, Row> rows;

    private MueTable(Map<String, Row> rows) {
        this.rows = rows;
    }

    public static MueTable load(Path planDir) {
        Map<String, Row> rows = new HashMap<>();
        for (String[] c : PlanCsv.rows(planDir.resolve("unit_limits.csv"))) {
            rows.put(c[0], new Row(Integer.parseInt(c[1]), Integer.parseInt(c[2])));
        }
        return new MueTable(rows);
    }

    /**
     * EDT-3: the unit limit of {@code code}. Empty only when the code has no row; a limit of 0 is a limit. The table
     * is not dated, so {@code dos} does not change the answer (G-1 is met by the caller passing the line's DOS).
     */
    public OptionalInt limitFor(String code, LocalDate dos) {
        Row row = rows.get(code);
        return row == null ? OptionalInt.empty() : OptionalInt.of(row.limit());
    }

    /** EDT-3: indicators 2 and 3 sum units over the claim's lines for the code and DOS; indicator 1 judges each line. */
    public boolean sumsAcrossLines(String code) {
        Row row = rows.get(code);
        return row != null && (row.indicator() == 2 || row.indicator() == 3);
    }
}
