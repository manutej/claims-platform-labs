package lab.claims.adjudication;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import lab.claims.contract.ClaimRecord.Denial;

/** ADJ-4: coverage is decided on the date of service. */
record Eligibility(Map<String, Member> members) {

    /** One row of {@code members.jsonl}. Empty {@code coverageEnd} and {@code dateOfDeath} are null. */
    record Member(String planId, String coverageStart, String coverageEnd, String dateOfDeath,
            long deductibleMetCents) {}

    /** Reads {@code members.jsonl} from the plan directory. */
    static Eligibility load(Path plan) {
        ObjectMapper json = new ObjectMapper();
        Map<String, Member> members = new HashMap<>();
        try {
            for (String text : Files.readAllLines(plan.resolve("members.jsonl"))) {
                if (!text.isBlank()) {
                    JsonNode row = json.readTree(text);
                    members.put(row.get("member_id").asText(), new Member(row.get("plan_id").asText(),
                            row.get("coverage_start").asText(), textOrNull(row, "coverage_end"),
                            textOrNull(row, "date_of_death"), row.get("deductible_met_cents").asLong()));
                }
            }
        } catch (IOException e) {
            throw new UncheckedIOException("cannot read plan table members.jsonl", e);
        }
        return new Eligibility(members);
    }

    private static String textOrNull(JsonNode row, String field) {
        return row.hasNonNull(field) ? row.get(field).asText() : null;
    }

    /** The member's row; only called for a member that {@link #check} found covered. */
    Member member(String memberId) {
        return members.get(memberId);
    }

    /**
     * ADJ-4: payable only if {@code coverage_start <= DOS <= coverage_end} and ({@code date_of_death} is empty or
     * {@code DOS <= date_of_death}). An empty {@code coverage_end} never ends. A member with no row is not covered.
     *
     * @return the denial (law ADJ-4, reason PLAN-131) when not covered, empty when covered
     */
    Optional<Denial> check(String memberId, String dos) {
        Member m = members.get(memberId);
        boolean covered = m != null
                && m.coverageStart().compareTo(dos) <= 0
                && (m.coverageEnd() == null || dos.compareTo(m.coverageEnd()) <= 0)
                && (m.dateOfDeath() == null || dos.compareTo(m.dateOfDeath()) <= 0);
        return covered ? Optional.empty() : Optional.of(new Denial("ADJ-4", "PLAN-131"));
    }
}
