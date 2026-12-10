package lab.claims.edits;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

/** Reads a plan table (data/plan/*.csv): a leading comment block, one header row, then data rows. */
final class PlanCsv {
    private PlanCsv() {}

    /** Data rows as cell arrays; blank lines, {@code #} comments and the header row are skipped. */
    static List<String[]> rows(Path file) {
        try {
            return Files.readAllLines(file, StandardCharsets.UTF_8).stream()
                    .filter(text -> !text.isBlank() && !text.startsWith("#"))
                    .skip(1)
                    .map(text -> text.split(",", -1))
                    .toList();
        } catch (IOException e) {
            throw new UncheckedIOException("unreadable plan table " + file.getFileName(), e);
        }
    }
}
