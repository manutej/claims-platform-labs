package lab.claims.adjudication;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;

/** ARCHITECTURE §4, R-18: {@code POST /v1/adjudicate} on the JDK's own server, bound to localhost only. */
public final class HttpMain {
    private HttpMain() {}

    /** Starts the server on {@code port} (0 picks a free port) and returns it already started. */
    public static HttpServer start(Path planDir, int port) throws IOException {
        HttpServer server = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), port), 0);
        server.createContext("/v1/adjudicate", exchange -> handle(exchange, planDir));
        server.start();
        return server;
    }

    /** 200 with the record; 405 for another method; 400 for a body that is not an edited claim (no claim content). */
    private static void handle(HttpExchange exchange, Path planDir) throws IOException {
        try (exchange) {
            if (!"POST".equals(exchange.getRequestMethod())) {
                exchange.getResponseHeaders().add("Allow", "POST");
                reply(exchange, 405, "method not allowed");
                return;
            }
            String body = new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8);
            try {
                exchange.getResponseHeaders().add("Content-Type", "application/json");
                reply(exchange, 200, AdjudicationCli.adjudicateClaim(body, planDir));
            } catch (IllegalArgumentException | java.time.DateTimeException e) {
                reply(exchange, 400, "not an edited-claim record");
            } catch (RuntimeException e) {
                reply(exchange, 500, "adjudication failed");
            }
        }
    }

    private static void reply(HttpExchange exchange, int status, String text) throws IOException {
        byte[] bytes = text.getBytes(StandardCharsets.UTF_8);
        exchange.sendResponseHeaders(status, bytes.length);
        exchange.getResponseBody().write(bytes);
    }

    /** {@code --plan DIR} (default data/plan) and {@code --port N} (default 8080). */
    public static void main(String[] args) throws IOException {
        Path plan = Path.of("data/plan");
        int port = 8080;
        for (int i = 0; i + 1 < args.length; i += 2) {
            switch (args[i]) {
                case "--plan" -> plan = Path.of(args[i + 1]);
                case "--port" -> port = Integer.parseInt(args[i + 1]);
                default -> System.exit(2);
            }
        }
        start(plan, port);
    }
}
