package lab.claims.contract;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.MapperFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** The canonical JSON writer and reader (G-5, CON-1, CON-2). The Python twin is claims_contract.canonical. */
public final class CanonicalJson {
    private static final ObjectMapper MAPPER = new ObjectMapper()
            .setPropertyNamingStrategy(PropertyNamingStrategies.SNAKE_CASE)
            .setSerializationInclusion(JsonInclude.Include.NON_NULL)
            .disable(MapperFeature.ALLOW_COERCION_OF_SCALARS)
            .disable(DeserializationFeature.ACCEPT_FLOAT_AS_INT)
            .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS);

    private static final List<String> CHAIN =
            List.of("claim", "coded-claim", "edited-claim", "adjudicated-claim", "audited-claim");
    private static final Map<String, Class<?>> SIDE = Map.of("reject", SideRecords.Reject.class,
            "appeal", SideRecords.Appeal.class, "appeal-decision", SideRecords.AppealDecision.class);

    private CanonicalJson() {}

    /** CON-2: a diagnosis or procedure code is stored upper-case with no dot; raw keeps the original. */
    public static String normalizeCode(String raw) {
        return raw.strip().replace(".", "").toUpperCase(Locale.ROOT);
    }

    /** CON-1: read a record of the named schema into its Java type and write it back canonically. */
    public static String roundTrip(String schema, String text) {
        Class<?> type = CHAIN.contains(schema) ? ClaimRecord.class : SIDE.get(schema);
        if (type == null) {
            throw new IllegalArgumentException("unknown schema: " + schema);
        }
        try {
            Object record = MAPPER.readValue(text, type);
            Shape.requireComplete(record, schema);
            if (record instanceof ClaimRecord claim) {
                requireSections(schema, claim);
            }
            return write(record);
        } catch (JsonProcessingException e) {
            throw new IllegalArgumentException("CON-1: " + schema + " record is not valid: " + e.getOriginalMessage(), e);
        }
    }

    /** CON-3: the schema names how many stage sections a record carries; they are the first ones, in order. */
    private static void requireSections(String schema, ClaimRecord claim) {
        List<String> expected = ClaimRecord.SECTIONS.subList(0, CHAIN.indexOf(schema));
        if (!expected.equals(claim.sections())) {
            throw new IllegalArgumentException("CON-3: " + schema + " must carry sections " + expected
                    + " but carries " + claim.sections());
        }
    }

    /** G-5: UTF-8 text, keys sorted, no insignificant spaces, one record per line (trailing LF). */
    public static String write(Object record) {
        StringBuilder out = new StringBuilder();
        emit(MAPPER.valueToTree(record), out);
        return out.append('\n').toString();
    }

    private static void emit(JsonNode node, StringBuilder out) {
        if (node.isObject()) {
            List<String> keys = new ArrayList<>();
            node.fieldNames().forEachRemaining(keys::add);
            Collections.sort(keys);
            out.append('{');
            for (String key : keys) {
                out.append(out.charAt(out.length() - 1) == '{' ? "" : ",");
                quote(key, out);
                out.append(':');
                emit(node.get(key), out);
            }
            out.append('}');
        } else if (node.isArray()) {
            out.append('[');
            for (int i = 0; i < node.size(); i++) {
                out.append(i == 0 ? "" : ",");
                emit(node.get(i), out);
            }
            out.append(']');
        } else if (node.isTextual()) {
            quote(node.textValue(), out);
        } else if (node.isIntegralNumber() || node.isBoolean()) {
            out.append(node.toString());
        } else {
            throw new IllegalArgumentException("G-2: only integers are written, found " + node.getNodeType());
        }
    }

    private static void quote(String text, StringBuilder out) {
        out.append('"');
        for (char c : text.toCharArray()) {
            switch (c) {
                case '"' -> out.append("\\\"");
                case '\\' -> out.append("\\\\");
                case '\n' -> out.append("\\n");
                case '\r' -> out.append("\\r");
                case '\t' -> out.append("\\t");
                case '\b' -> out.append("\\b");
                case '\f' -> out.append("\\f");
                default -> out.append(c < 0x20 ? String.format("\\u%04x", (int) c) : String.valueOf(c));
            }
        }
        out.append('"');
    }
}
