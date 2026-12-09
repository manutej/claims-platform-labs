package lab.claims.adjudication;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.OptionalLong;
import lab.claims.contract.ClaimRecord.Adjustment;
import lab.claims.contract.ClaimRecord.Line;

/** ADJ-2: the price comes from an explicit place-of-service table. */
record Pricing(Map<String, String> rateClassByPos, List<Map<String, String>> fees) {

    /** Reads {@code pos_rate_class.csv} and {@code fee_schedule.csv} from the plan directory. */
    static Pricing load(Path plan) {
        Map<String, String> rateClass = new HashMap<>();
        for (Map<String, String> row : csvRows(plan.resolve("pos_rate_class.csv"))) {
            rateClass.put(row.get("pos"), row.get("rate_class"));
        }
        return new Pricing(rateClass, csvRows(plan.resolve("fee_schedule.csv")));
    }

    /**
     * ADJ-2: {@code allowed = min(billed, fee(code, rate_class, DOS) * units)}. A place of service missing from the
     * table has no default class, and a code with no fee row on or before the DOS has no price: both give empty,
     * which the caller denies with PLAN-130.
     */
    OptionalLong allowedCents(Line line) {
        String rateClass = rateClassByPos.get(line.pos());
        if (rateClass == null) {
            return OptionalLong.empty();
        }
        OptionalLong fee = feeCents(line.procedure(), rateClass, line.dos());
        if (fee.isEmpty()) {
            return OptionalLong.empty();
        }
        return OptionalLong.of(Math.min(line.billedCents(), Math.multiplyExact(fee.getAsLong(), (long) line.units())));
    }

    /** ADJ-2: the fee row for the code and rate class with the latest effective date on or before the DOS. */
    private OptionalLong feeCents(String code, String rateClass, String dos) {
        String latest = null;
        long fee = 0;
        for (Map<String, String> row : fees) {
            String effective = row.get("effective_date");
            boolean applies = row.get("code").equals(code) && row.get("rate_class").equals(rateClass)
                    && effective.compareTo(dos) <= 0;
            if (applies && (latest == null || effective.compareTo(latest) > 0)) {
                latest = effective;
                fee = Long.parseLong(row.get("fee_cents"));
            }
        }
        return latest == null ? OptionalLong.empty() : OptionalLong.of(fee);
    }

    /**
     * ADJ-2 (R-19, R-20): {@code billed - allowed} is a PLAN adjustment (PLAN-145, law ADJ-2). It is omitted when it
     * is zero, because no adjustment with amount 0 is written (G-6).
     */
    static List<Adjustment> writeOff(long billedCents, long allowedCents) {
        if (billedCents <= allowedCents) {
            return List.of();
        }
        return List.of(new Adjustment("PLAN", "PLAN-145", billedCents - allowedCents, "ADJ-2"));
    }

    /** Reads a plan CSV: lines starting with {@code #} and blank lines are skipped; the first row is the header. */
    static List<Map<String, String>> csvRows(Path file) {
        try {
            List<String> lines = Files.readAllLines(file).stream()
                    .filter(l -> !l.isBlank() && !l.startsWith("#")).toList();
            String[] header = lines.get(0).split(",", -1);
            List<Map<String, String>> rows = new ArrayList<>();
            for (String text : lines.subList(1, lines.size())) {
                String[] cells = text.split(",", -1);
                Map<String, String> row = new HashMap<>();
                for (int i = 0; i < header.length; i++) {
                    row.put(header[i], cells[i]);
                }
                rows.add(row);
            }
            return rows;
        } catch (IOException e) {
            throw new UncheckedIOException("cannot read plan table " + file.getFileName(), e);
        }
    }
}
