package lab.claims.contract;

/** Records outside the claim chain: reject (G-6), appeal and appeal-decision (APL-1..3). */
public final class SideRecords {
    private SideRecords() {}

    public record Reject(String schemaVersion, String claimId, String stage, String law, String reason) {}

    public record Evidence(@Opt String proofOfReceiptDate, @Opt String coverageCorrection,
            @Opt Integer unitsCorrection, @Opt String posCorrection, @Opt String note) {}

    public record Appeal(String schemaVersion, String appealId, String claimId, int line, String decisionDate,
            String filedDate, Evidence evidence) {}

    public record AppealDecision(String schemaVersion, String appealId, String claimId, int line, String outcome,
            String law, String reason, long netCents) {}
}
