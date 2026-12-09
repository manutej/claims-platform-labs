package lab.claims.adjudication;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import lab.claims.contract.ClaimRecord.Adjustment;
import lab.claims.contract.Money;

/** ADJ-3: member share comes only from member-group adjustments. */
record Benefits(Map<String, Row> rowsByPlanAndNetwork, Map<String, String> networkByNpi) {

    /** A benefit row: the deductible in cents and the coinsurance in basis points (G-2). */
    record Row(long deductibleCents, int coinsuranceBps) {}

    /** What one payable line splits into: deductible taken, coinsurance, and what the plan pays. */
    record Share(long deductibleCents, long coinsuranceCents, long paidCents) {}

    /** Reads {@code benefits.csv} and {@code providers.jsonl} from the plan directory. */
    static Benefits load(Path plan) {
        Map<String, Row> rows = new HashMap<>();
        for (Map<String, String> r : Pricing.csvRows(plan.resolve("benefits.csv"))) {
            rows.put(r.get("plan_id") + "|" + r.get("network"),
                    new Row(Long.parseLong(r.get("deductible_cents")), Integer.parseInt(r.get("coinsurance_bps"))));
        }
        Map<String, String> networks = new HashMap<>();
        try {
            for (String text : Files.readAllLines(plan.resolve("providers.jsonl"))) {
                if (!text.isBlank()) {
                    JsonNode p = new ObjectMapper().readTree(text);
                    networks.put(p.get("npi").asText(), p.get("network").asText());
                }
            }
        } catch (IOException e) {
            throw new UncheckedIOException("cannot read plan table providers.jsonl", e);
        }
        return new Benefits(rows, networks);
    }

    /**
     * ADJ-3 (R-21): the benefit row is the member's plan and the network of the claim's rendering NPI. An NPI with
     * no row in {@code providers.jsonl} is {@code out}.
     */
    Row rowFor(String planId, String renderingNpi) {
        String network = networkByNpi.getOrDefault(renderingNpi, "out");
        Row row = rowsByPlanAndNetwork.get(planId + "|" + network);
        if (row == null) {
            throw new IllegalStateException("no benefit row for a plan and network");
        }
        return row;
    }

    /**
     * ADJ-3 (R-22): deductible remaining is {@code max(0, deductible - met)} less what earlier lines of this claim
     * used; it is taken from the allowed amount first, then coinsurance is {@code Money.pct(rest, bps)} (G-2), and
     * the plan pays the rest. Nothing carries to another claim.
     */
    static Share share(long allowedCents, Row row, long metCents, long usedByEarlierLines) {
        long remaining = Math.max(0, row.deductibleCents() - metCents) - usedByEarlierLines;
        long deductible = Math.min(allowedCents, remaining);
        long rest = allowedCents - deductible;
        long coinsurance = Money.pct(rest, row.coinsuranceBps());
        return new Share(deductible, coinsurance, rest - coinsurance);
    }

    /**
     * ADJ-3 (R-20): the member's share as MEMB adjustments, deductible (MEMB-201) then coinsurance (MEMB-202), both
     * law ADJ-3. A zero amount is not written (G-6).
     */
    static List<Adjustment> memberAdjustments(Share share) {
        List<Adjustment> out = new ArrayList<>();
        if (share.deductibleCents() > 0) {
            out.add(new Adjustment("MEMB", "MEMB-201", share.deductibleCents(), "ADJ-3"));
        }
        if (share.coinsuranceCents() > 0) {
            out.add(new Adjustment("MEMB", "MEMB-202", share.coinsuranceCents(), "ADJ-3"));
        }
        return out;
    }
}
