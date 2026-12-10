package lab.claims.contract;

import java.util.List;

/**
 * The claim chain, from intake output to audited record (CON-1, CON-3): the intake fields plus at most four stage
 * sections, each added by exactly one stage. Hand-written to match contracts/*.schema.json; not generated.
 * Components marked {@link Opt} may be absent; every other component is required.
 */
public record ClaimRecord(String schemaVersion, String claimId, String receivedDate, Member member,
        String billingNpi, String renderingNpi, List<Diagnosis> diagnoses, List<Line> lines,
        @Opt Coding coding, @Opt Edits edits, @Opt Adjudication adjudication, @Opt Audit audit) {

    /** The stage sections in the order the stages add them (CON-3). */
    public static final List<String> SECTIONS = List.of("coding", "edits", "adjudication", "audit");

    public record Member(String memberId, String dob) {}

    /** {@code raw} is the original text and is never rewritten (CON-2). */
    public record Diagnosis(int seq, String raw) {}

    public record Line(int line, String dos, String pos, String procedure, List<String> modifiers, int units,
            long billedCents, List<Integer> dx) {
        /** CON-2: modifiers are a sorted array. */
        public Line {
            if (!modifiers.equals(modifiers.stream().sorted().distinct().toList())) {
                throw new IllegalArgumentException("CON-2: modifiers must be sorted and unique: " + modifiers);
            }
        }
    }

    public record Coding(String releaseId, String status, List<CodedDx> diagnoses) {}

    public record CodedDx(int seq, String code) {
        /** CON-2: a stored code is upper-case with no dot. */
        public CodedDx {
            if (!code.equals(CanonicalJson.normalizeCode(code))) {
                throw new IllegalArgumentException("CON-2: code is not in stored form: " + code);
            }
        }
    }

    public record Edits(String tablesVersion, List<EditLine> lines) {}

    public record EditLine(int line, String status, @Opt String law, @Opt String reason) {}

    public record Adjudication(List<AdjLine> lines) {}

    public record AdjLine(int line, long allowedCents, long paidCents, List<Adjustment> adjustments,
            @Opt Denial denial) {}

    public record Adjustment(String group, String reason, long amountCents, String law) {}

    public record Denial(String law, String reason) {}

    public record Audit(List<Finding> findings) {}

    /** AUD-2: a finding names its rule, its law and its evidence. */
    public record Finding(String rule, String law, List<String> evidence) {}

    /** The names of the sections this record carries, in section order. */
    public List<String> sections() {
        List<Object> present = java.util.Arrays.asList(coding, edits, adjudication, audit);
        return java.util.stream.IntStream.range(0, SECTIONS.size()).filter(i -> present.get(i) != null)
                .mapToObj(SECTIONS::get).toList();
    }
}
