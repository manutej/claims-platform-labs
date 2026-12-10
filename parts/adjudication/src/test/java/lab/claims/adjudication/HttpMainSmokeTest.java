package lab.claims.adjudication;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assertions.fail;

import com.fasterxml.jackson.databind.JsonNode;
import com.sun.net.httpserver.HttpServer;
import java.lang.reflect.Method;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse;
import java.net.http.HttpResponse.BodyHandlers;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;

class HttpMainSmokeTest {
    // R-18 (spec/WAVE2-RULINGS.md): HttpMain.start(Path planDir, int port) returns a started server.
    // ARCHITECTURE.md §4: adjudication ships HttpMain on com.sun.net.httpserver. POST /v1/adjudicate takes one
    // edited-claim record and returns one adjudicated record, calling the same function the CLI calls.
    // Input: contracts/examples/edited-claim.01.json. Expected body: contracts/examples/adjudicated-claim.01.json,
    // the golden adjudicated record for that same input (same claim, edits and coding; adds the adjudication section).
    // The server is started on port 0, so the operating system picks a free port.

    @Test
    void startsOnAFreePortAndAnswersOneRequest() throws Exception {
        Class<?> type = AdjSupport.loadOrFail("lab.claims.adjudication.HttpMain");
        Method start = AdjSupport.methodOrFail(type, "start", Path.class, int.class);
        Object started = start.invoke(null, AdjSupport.planDir(), 0);
        if (!(started instanceof HttpServer server)) {
            fail("HttpMain.start must return a com.sun.net.httpserver.HttpServer");
            return;
        }
        try {
            // Verifier follow-up (spec/ARCHITECTURE.md §4): HttpMain binds only to the loopback address, never to a
            // wildcard such as 0.0.0.0, so the record is reachable from this machine only.
            assertTrue(server.getAddress().getAddress().isLoopbackAddress(),
                    "ARCHITECTURE §4: HttpMain binds only to loopback, but the server is bound to "
                            + server.getAddress().getAddress());
            int port = server.getAddress().getPort();
            String request = Files.readString(AdjSupport.repoRoot().resolve("contracts/examples/edited-claim.01.json"));
            HttpResponse<String> response = HttpClient.newHttpClient().send(
                    HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + "/v1/adjudicate"))
                            .header("Content-Type", "application/json")
                            .POST(BodyPublishers.ofString(request))
                            .build(),
                    BodyHandlers.ofString());

            assertEquals(200, response.statusCode(), "ARCHITECTURE §4: POST /v1/adjudicate answers 200");
            JsonNode golden = AdjSupport.example("adjudicated-claim.01");
            assertEquals(golden, AdjSupport.JSON.readTree(response.body()),
                    "ARCHITECTURE §4: the response is the adjudicated record for edited-claim.01 (contracts/examples/adjudicated-claim.01.json)");
        } finally {
            server.stop(0);
        }
    }
}
