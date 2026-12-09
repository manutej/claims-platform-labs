package lab.claims.contract;

/** Money is integer cents (G-2). No float or double ever holds an amount. */
public final class Money {
    private Money() {}

    /** G-2: the only rounding point. {@code cents * bps / 10000}, rounded half up, in integer arithmetic. */
    public static long pct(long cents, int bps) {
        return Math.floorDiv(Math.addExact(Math.multiplyExact(cents, (long) bps), 5_000L), 10_000L);
    }
}
