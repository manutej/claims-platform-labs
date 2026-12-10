package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.assertEquals;

import lab.claims.contract.Money;
import org.junit.jupiter.api.Test;

class G2MoneyTest {
    // G-2 Law: every amount is integer cents; the only rounding point is Money.pct(cents, bps), which rounds half up.
    // Money.pct already exists in libs/contract-java (the G-2 Java half). This test pins its arithmetic at the
    // adjudication part's boundary. The witness that matters for ADJ-3 is in Adj3BenefitsTest.g2HalfCentWitnessRoundsHalfUp.

    @Test
    void pctRoundsHalfUpInIntegerArithmetic() {
        // G-2 Yes: 350 cents at 3500 bps gives 123 (122.5 rounds half up).
        assertEquals(123L, Money.pct(350L, 3500),
                "G-2 Yes: 350 cents at 3500 bps is 122.5, which rounds half up to 123");

        // G-2 No: (long)(1013 * 0.2) gives 202 where the law gives 203. 1013 cents at 2000 bps is 202.6, which
        // rounds half up to 203.
        assertEquals(203L, Money.pct(1013L, 2000),
                "G-2 No: 1013 cents at 2000 bps is 202.6, which rounds half up to 203 and not truncated 202");
    }
}
