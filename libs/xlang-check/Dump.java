import lab.claims.contract.CanonicalJson;
import java.nio.file.Files;
import java.nio.file.Path;

/** Writes CanonicalJson.roundTrip(schema, file) to stdout. Run by check.sh with `java -cp ... Dump.java`. */
public class Dump {
    public static void main(String[] args) throws Exception {
        System.out.write(CanonicalJson.roundTrip(args[0], Files.readString(Path.of(args[1]))).getBytes("UTF-8"));
        System.out.flush();
    }
}
