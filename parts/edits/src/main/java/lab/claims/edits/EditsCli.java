package lab.claims.edits;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.List;
import lab.claims.contract.CanonicalJson;
import lab.claims.contract.ClaimRecord;
import lab.claims.contract.ClaimRecord.EditLine;
import lab.claims.contract.ClaimRecord.Edits;
import lab.claims.contract.ClaimRecord.Line;

/**
 * The edits stage (EDT-1 to EDT-3): coded-claim records in, edited-claim records out (R-1, R-14, R-15).
 * Entry points: {@link #editClaim(String, Path)} for one record, {@link #main(String[])} for stdin to stdout.
 */
public final class EditsCli {
    /** R-38: the one tables version written to every edited record. */
    public static final String TABLES_VERSION = "plan-2026.4";

    private static final String DEFAULT_PLAN = "data/plan";
    private static final ObjectMapper READER = new ObjectMapper()
            .setPropertyNamingStrategy(PropertyNamingStrategies.SNAKE_CASE);

    private EditsCli() {}

    /** R-1: exit 0 when the run finished, 2 for a usage error, 1 for unreadable tables or a bad input line. */
    public static void main(String[] args) {
        int code = run(args, System.in, System.out, System.err);
        if (code != 0) {
            System.exit(code);
        }
    }

    static int run(String[] args, InputStream in, PrintStream out, PrintStream err) {
        Path plan = planDir(args);
        if (plan == null) {
            err.println("usage: EditsCli [--plan DIR] < coded.jsonl > edited.jsonl");
            return 2;
        }
        try {
            Tables tables = Tables.load(plan);
            return stream(in, out, err, tables);
        } catch (RuntimeException e) {
            err.println("edits: cannot read the plan tables in " + plan);
            return 1;
        }
    }

    /** R-1: {@code --plan DIR} is the only flag; no flag means the default directory, anything else is null. */
    static Path planDir(String[] args) {
        if (args.length == 0) {
            return Path.of(DEFAULT_PLAN);
        }
        return args.length == 2 && args[0].equals("--plan") ? Path.of(args[1]) : null;
    }

    private static int stream(InputStream in, PrintStream out, PrintStream err, Tables tables) {
        int number = 0;
        int denied = 0;
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8))) {
            for (String text = reader.readLine(); text != null; text = reader.readLine()) {
                number++;
                ClaimRecord edited = edit(text, tables);
                denied += (int) edited.edits().lines().stream().filter(l -> l.status().equals("deny")).count();
                out.print(CanonicalJson.write(edited));
            }
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        } catch (IllegalArgumentException e) {
            err.println("edits: input line " + number + " is not a coded-claim record");
            return 1;
        }
        out.flush();
        err.println("edits: claims=" + number + " denied_lines=" + denied);
        return 0;
    }

    /** R-14: one coded-claim record in, one canonical edited-claim record out, with no line feed. */
    public static String editClaim(String codedClaimJson, Path planDir) {
        String written = CanonicalJson.write(edit(codedClaimJson, Tables.load(planDir)));
        return written.substring(0, written.length() - 1);
    }

    /** G-5: the edited record is the coded record plus an {@code edits} section, line for line. */
    private static ClaimRecord edit(String codedClaimJson, Tables tables) {
        CanonicalJson.roundTrip("coded-claim", codedClaimJson);
        ClaimRecord coded = parse(codedClaimJson);
        List<EditLine> results = coded.lines().stream().map(line -> judgeLine(line, coded.lines(), tables)).toList();
        return new ClaimRecord(coded.schemaVersion(), coded.claimId(), coded.receivedDate(),
                coded.member(), coded.billingNpi(), coded.renderingNpi(), coded.diagnoses(), coded.lines(),
                coded.coding(), new Edits(TABLES_VERSION, results), null, null);
    }

    /** G-6 and R-35: a line gets one result; EDT-1/EDT-2 are judged before EDT-3. */
    static EditLine judgeLine(Line line, List<Line> claim, Tables tables) {
        return PtpEdit.judge(line, claim, tables.ptp())
                .or(() -> MueEdit.judge(line, claim, tables.mue()))
                .orElseGet(() -> new EditLine(line.line(), "pass", null, null));
    }

    private static ClaimRecord parse(String text) {
        try {
            return READER.readValue(text, ClaimRecord.class);
        } catch (JsonProcessingException e) {
            throw new IllegalArgumentException("not a coded-claim record", e);
        }
    }

    /** The two plan tables the edits read, loaded once per run. */
    record Tables(PtpTable ptp, MueTable mue) {
        static Tables load(Path planDir) {
            return new Tables(PtpTable.load(planDir), MueTable.load(planDir));
        }
    }
}
