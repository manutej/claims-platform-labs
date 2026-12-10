package lab.claims.contract;

import static org.junit.jupiter.api.Assertions.fail;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.stream.Stream;

/**
 * Test-side access to the product by reflection, so that a missing class or method fails as an assertion
 * (the test still compiles) rather than as a compile or collection error. Entry points the spec does not name
 * (the interface the green cell must provide): CanonicalJson.roundTrip(String schema, String text) and
 * CanonicalJson.normalizeCode(String raw). Both return String.
 */
final class ContractTestSupport {
    static final ObjectMapper JSON = new ObjectMapper();

    private ContractTestSupport() {}

    static Path fixtures() {
        Path dir = Path.of("").toAbsolutePath();
        while (dir != null && !Files.isDirectory(dir.resolve("acceptance/fixtures/contract"))) {
            dir = dir.getParent();
        }
        if (dir == null) {
            fail("acceptance/fixtures/contract not found above the working directory");
        }
        return dir.resolve("acceptance/fixtures/contract");
    }

    static List<Path> examples() throws IOException {
        try (Stream<Path> files = Files.list(fixtures())) {
            return files.filter(p -> p.toString().endsWith(".json")).sorted().toList();
        }
    }

    /** "adjudicated-claim.01.json" gives "adjudicated-claim". */
    static String schemaName(Path example) {
        return example.getFileName().toString().split("\\.")[0];
    }

    static Method canonicalMethod(String name, Class<?>... parameters) {
        Class<?> type;
        try {
            type = Class.forName("lab.claims.contract.CanonicalJson");
        } catch (ClassNotFoundException missing) {
            fail("lab.claims.contract.CanonicalJson does not exist yet");
            return null;
        }
        try {
            return type.getMethod(name, parameters);
        } catch (NoSuchMethodException missing) {
            fail("lab.claims.contract.CanonicalJson." + name + " does not exist yet");
            return null;
        }
    }

    static Object call(Method method, Object... arguments) {
        try {
            return method.invoke(null, arguments);
        } catch (InvocationTargetException thrown) {
            fail("CanonicalJson." + method.getName() + " threw " + thrown.getCause());
            return null;
        } catch (IllegalAccessException denied) {
            fail("CanonicalJson." + method.getName() + " is not public static: " + denied.getMessage());
            return null;
        }
    }
}
