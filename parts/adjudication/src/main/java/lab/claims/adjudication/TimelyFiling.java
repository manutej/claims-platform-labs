package lab.claims.adjudication;

import java.time.LocalDate;
import java.util.Optional;
import lab.claims.contract.ClaimRecord.Denial;

/** ADJ-1: timely filing is one calendar year, inclusive. */
final class TimelyFiling {
    private TimelyFiling() {}

    /**
     * ADJ-1: a line is timely when {@code received <= DOS plus one calendar year}. Java's {@code plusYears} turns
     * 29 February into 28 February, which is exactly the law's leap-day rule.
     *
     * @return the denial (law ADJ-1, reason PLAN-129) when the line is late, empty when it is timely
     */
    static Optional<Denial> check(String dos, String receivedDate) {
        LocalDate lastTimelyDay = LocalDate.parse(dos).plusYears(1);
        boolean late = LocalDate.parse(receivedDate).isAfter(lastTimelyDay);
        return late ? Optional.of(new Denial("ADJ-1", "PLAN-129")) : Optional.empty();
    }
}
