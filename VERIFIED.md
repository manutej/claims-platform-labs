# Verification record (repository root)

(`data/VERIFIED.md` is the separate record for the reference-data layer.)

## Wave 0: toolchain pins (2026-12-09)

Versions resolved from the registries on 2026-12-09 and pinned exactly. Maven plugins not listed here
(clean, resources, install) take the defaults of Maven 3.9.11, which the wrapper pins.

| Ecosystem | Item | Pinned | Where |
|---|---|---|---|
| Python | runtime | 3.12 (`>=3.12,<3.13`; built here on 3.12.3) | member `pyproject.toml` |
| Python | uv | 0.11.32 (installed tool) | not pinned in repo |
| Python | uv_build (build backend) | 0.13.13 | member `pyproject.toml` |
| Python | pydantic (runtime) | 2.14.4 | `libs/contract-py/pyproject.toml` |
| Python | pytest | 9.2.0 | root dev group |
| Python | ruff | 0.17.6 | root dev group |
| Python | mypy | 2.4.1 | root dev group |
| Python | jsonschema | 4.26.0 | root dev group |
| Java | release | 21 (JDK 21 installed) | `pom.xml` |
| Java | Maven (wrapper) | 3.9.11, wrapper plugin 3.3.4 | `.mvn/wrapper/maven-wrapper.properties` |
| Java | junit-jupiter | 5.14.5 (latest 5.x; 6.1.3 exists, brief says JUnit 5) | `pom.xml` |
| Java | jackson-databind (runtime) | 2.23.0 | `pom.xml` |
| Java | maven-compiler-plugin | 3.16.0 | `pom.xml` |
| Java | maven-surefire-plugin | 3.6.1 | `pom.xml` |
| Java | maven-jar-plugin | 3.5.0 | `pom.xml` |
| Java | maven-dependency-plugin | 3.11.0 | `pom.xml` |

Transitive Python versions are fixed by the committed `uv.lock`.

Finding: `-DskipTests` in the spec'd setup command leaves surefire's JUnit provider unresolved, so `./mvnw -o verify`
fails offline. `./lab setup` therefore runs `./mvnw -q -B package dependency:go-offline` without `-DskipTests`.

## Wave 0 independent verifier (2026-12-09, clean clone at a2978c8)

PASS for 0.1, 0.2, 0.3, 0.5; 0.4 (class-machine timing) NOT RUN.
`./lab test`: Python 4/4, Java 3/3. `test_lab.sh` 16/16. `bun test tools/` 16/16. Real offline run exit 0, and
`./lab test` under `unshare -rn` exit 0. Planted faults: 1,000-line file in parts/intake -> budget exit 1
("1001 lines, cap 450"); broken Java and Python smoke tests -> `./lab test` exit 1. Test files unchanged since red.
Note: budget lists parts/appeals (cap 400), which does not exist yet; the learner builds it in G1.
