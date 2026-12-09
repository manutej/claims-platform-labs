package lab.claims.adjudication;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.OptionalLong;
import lab.claims.contract.CanonicalJson;
import lab.claims.contract.ClaimRecord;
import lab.claims.contract.ClaimRecord.AdjLine;
import lab.claims.contract.ClaimRecord.Adjudication;
import lab.claims.contract.ClaimRecord.Adjustment;
import lab.claims.contract.ClaimRecord.Denial;
import lab.claims.contract.ClaimRecord.EditLine;
import lab.claims.contract.ClaimRecord.Line;

/**
 * Adjudication stage (ADJ-1..4, R-1, R-18): one edited-claim record in, one adjudicated-claim record out. The CLI and
 * {@link HttpMain} both call {@link #adjudicateClaim}. Line order of checks (R-35): an edits denial stands (S-3),
 * then ADJ-1, ADJ-2, ADJ-4; ADJ-3 applies only to a line still payable.
 */
public final class AdjudicationCli {
    private static final ObjectMapper READER = new ObjectMapper()
            .setPropertyNamingStrategy(PropertyNamingStrategies.SNAKE_CASE)
            .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS);

    /** The four plan tables this stage reads, loaded once per run. */
    record Plan(Pricing pricing, Benefits benefits, Eligibility eligibility) {
        static Plan load(Path dir) {
            return new Plan(Pricing.load(dir), Benefits.load(dir), Eligibility.load(dir));
        }
    }

    private AdjudicationCli() {}

    /** R-18: one edited-claim JSON record in, one canonical adjudicated-claim JSON record (with trailing LF) out. */
    public static String adjudicateClaim(String editedClaimJson, Path planDir) {
        return adjudicate(editedClaimJson, Plan.load(planDir));
    }

    static String adjudicate(String editedClaimJson, Plan plan) {
        CanonicalJson.roundTrip("edited-claim", editedClaimJson);
        ClaimRecord claim;
        try {
            claim = READER.readValue(editedClaimJson, ClaimRecord.class);
        } catch (JsonProcessingException e) {
            throw new IllegalArgumentException("CON-1: not an edited-claim record", e);
        }
        ClaimRecord out = new ClaimRecord(claim.schemaVersion(), claim.claimId(), claim.receivedDate(),
                claim.member(), claim.billingNpi(), claim.renderingNpi(), claim.diagnoses(), claim.lines(),
                claim.coding(), claim.edits(), new Adjudication(adjudicateLines(claim, plan)), null);
        return CanonicalJson.write(out);
    }

    /** ADJ-3: lines are judged in line order because the deductible is used up line by line within the claim. */
    private static List<AdjLine> adjudicateLines(ClaimRecord claim, Plan plan) {
        List<AdjLine> results = new ArrayList<>();
        long deductibleUsed = 0;
        for (Line line : claim.lines()) {
            AdjLine result = adjudicateLine(claim, line, editFor(claim, line), plan, deductibleUsed);
            deductibleUsed += result.adjustments().stream()
                    .filter(a -> a.reason().equals("MEMB-201")).mapToLong(Adjustment::amountCents).sum();
            results.add(result);
        }
        return results;
    }

    private static EditLine editFor(ClaimRecord claim, Line line) {
        return claim.edits().lines().stream().filter(e -> e.line() == line.line()).findFirst()
                .orElseThrow(() -> new IllegalArgumentException("CON-3: no edits result for a line"));
    }

    /** R-35: first refusal wins, in the order edits (S-3), ADJ-1, ADJ-2, ADJ-4; otherwise the line is payable. */
    private static AdjLine adjudicateLine(ClaimRecord claim, Line line, EditLine edit, Plan plan, long used) {
        Optional<Denial> refusal = editsDenial(edit);
        if (refusal.isEmpty()) {
            refusal = TimelyFiling.check(line.dos(), claim.receivedDate());
        }
        OptionalLong allowed = refusal.isEmpty() ? plan.pricing().allowedCents(line) : OptionalLong.empty();
        if (refusal.isEmpty() && allowed.isEmpty()) {
            refusal = Optional.of(new Denial("ADJ-2", "PLAN-130"));
        }
        if (refusal.isEmpty()) {
            refusal = plan.eligibility().check(claim.member().memberId(), line.dos());
        }
        if (refusal.isPresent()) {
            return denied(line, refusal.get());
        }
        return payable(claim, line, allowed.getAsLong(), plan, used);
    }

    /** S-3: a line that edits denied stays denied, with the edit's own law and reason. */
    private static Optional<Denial> editsDenial(EditLine edit) {
        if (!"deny".equals(edit.status())) {
            return Optional.empty();
        }
        return Optional.of(new Denial(Objects.requireNonNull(edit.law()), Objects.requireNonNull(edit.reason())));
    }

    /** R-35: a denied line has allowed 0, paid 0, a denial, and one PLAN adjustment equal to billed. */
    private static AdjLine denied(Line line, Denial denial) {
        Adjustment all = new Adjustment("PLAN", denial.reason(), line.billedCents(), denial.law());
        return new AdjLine(line.line(), 0, 0, List.of(all), denial);
    }

    /** ADJ-2 write-off, then ADJ-3 member share; G-2: billed = paid + the sum of the adjustments. */
    private static AdjLine payable(ClaimRecord claim, Line line, long allowed, Plan plan, long used) {
        Eligibility.Member member = plan.eligibility().member(claim.member().memberId());
        Benefits.Row row = plan.benefits().rowFor(member.planId(), claim.renderingNpi());
        Benefits.Share share = Benefits.share(allowed, row, member.deductibleMetCents(), used);
        List<Adjustment> adjustments = new ArrayList<>(Pricing.writeOff(line.billedCents(), allowed));
        adjustments.addAll(Benefits.memberAdjustments(share));
        return new AdjLine(line.line(), allowed, share.paidCents(), adjustments, null);
    }

    /** R-1: {@code --plan DIR} (default data/plan); records on stdin, one per line, records on stdout, logs on stderr. */
    public static void main(String[] args) {
        int code = run(args, System.in, System.out, System.err);
        if (code != 0) {
            System.exit(code);
        }
    }

    /** R-1 exit codes: 0 finished, 2 usage error, 1 anything else. Messages carry no claim content (G-4). */
    static int run(String[] args, InputStream in, OutputStream out, PrintStream err) {
        Path planDir = Path.of("data/plan");
        if (args.length == 2 && args[0].equals("--plan")) {
            planDir = Path.of(args[1]);
        } else if (args.length != 0) {
            err.println("adjudication: usage: --plan DIR");
            return 2;
        }
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8))) {
            Plan plan = Plan.load(planDir);
            String text;
            for (int number = 1; (text = reader.readLine()) != null; number++) {
                if (text.isBlank()) {
                    continue;
                }
                try {
                    out.write(adjudicate(text, plan).getBytes(StandardCharsets.UTF_8));
                } catch (RuntimeException e) {
                    err.println("adjudication: input line " + number + " is not an adjudicable edited-claim record");
                    return 1;
                }
            }
            out.flush();
            return 0;
        } catch (IOException | RuntimeException e) {
            err.println("adjudication: cannot read the plan tables or the input");
            return 1;
        }
    }
}
