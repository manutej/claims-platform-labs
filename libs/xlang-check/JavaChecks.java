import java.nio.file.Files;
import java.nio.file.Path;
import java.util.function.Supplier;
import lab.claims.contract.CanonicalJson;
import lab.claims.contract.Money;

/**
 * Java-side refusals and Money, run by check.sh (CON-1, CON-2, CON-3, G-2). Kept out of src/test so the red
 * tests' directory stays exactly as red wrote it. Exits 1 and names the first failed check.
 */
public class JavaChecks {
    static int failed = 0;

    static String ex(String name) throws Exception {
        return Files.readString(Path.of("contracts/examples/" + name + ".01.json"));
    }

    static void refuses(String what, Supplier<String> call) {
        try {
            call.get();
            System.out.println("FAIL (accepted): " + what);
            failed++;
        } catch (IllegalArgumentException e) {
            System.out.println("ok   refused: " + what + " -> " + e.getMessage().split("\n")[0]);
        }
    }

    static void equal(String what, long expected, long actual) {
        System.out.println((expected == actual ? "ok   " : "FAIL ") + what + " = " + actual);
        failed += expected == actual ? 0 : 1;
    }

    public static void main(String[] args) throws Exception {
        String adj = ex("adjudicated-claim").replace("paid_cents", "paidCents");
        refuses("CON-1 renamed field paidCents", () -> CanonicalJson.roundTrip("adjudicated-claim", adj));
        String missing = ex("claim").replace("\"billing_npi\":\"1900000010\",", "");
        refuses("CON-1 missing billing_npi", () -> CanonicalJson.roundTrip("claim", missing));
        String dotted = ex("coded-claim").replace("S72001A", "S72.001A");
        refuses("CON-2 dotted stored code", () -> CanonicalJson.roundTrip("coded-claim", dotted));
        String unsorted = ex("claim").replace("[\"RT\"]", "[\"XS\",\"RT\"]");
        refuses("CON-2 unsorted modifiers", () -> CanonicalJson.roundTrip("claim", unsorted));
        String coded = ex("coded-claim");
        refuses("CON-3 coded record under the claim schema", () -> CanonicalJson.roundTrip("claim", coded));
        refuses("CON-3 coded record under the edited schema", () -> CanonicalJson.roundTrip("edited-claim", coded));
        equal("G-2 pct(350, 3500)", 123, Money.pct(350, 3500));
        equal("G-2 pct(1013, 2000)", 203, Money.pct(1013, 2000));
        equal("G-2 pct(18500, 2000)", 3700, Money.pct(18500, 2000));
        System.exit(failed == 0 ? 0 : 1);
    }
}
