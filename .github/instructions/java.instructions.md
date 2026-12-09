---
applyTo: "parts/**/*.java"
description: "Java rules for edits and adjudication"
---
- Java 21, built with Maven through `./mvnw`. Run tests with `./lab test`.
- One static method per law. Its Javadoc starts `<LAW-ID>: <the law in one sentence>`.
- Records come from `lab.claims.contract`. Money is `long` cents through `Money` (G-2); no floating point.
- Tests are JUnit 5, named `<LawId><What>Test`, for example `Edt2ModifierTest`.
- Expected values come from the law's Yes and No examples, never from running the code.
