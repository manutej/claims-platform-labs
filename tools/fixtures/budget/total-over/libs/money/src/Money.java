/*
 * Money helpers for claims. Integer basis points only.
 */
package claims.money;

// Rounds half up.
public final class Money {
    /* not a constructor target */
    private Money() {}

    public static long pct(long amount, long bps) {
        return (amount * bps + 5000) / 10000;
    }
}
