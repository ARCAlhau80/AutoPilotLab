---
name: graph-cobol-to-java
description: Deterministic COBOL + Adabas → Java 17 + Oracle conversion using the Universal IR pipeline. Use whenever converting mainframe COBOL/CICS programs (online or batch) to Java 17+ with Oracle DDL. Covers: COBOL parsing, Adabas DML detection, FNR-to-table mapping, COPYBOOK resolution, Java record emission, Oracle DDL generation, and javac validation.
triggers:
  - graph-cobol-to-java
  - cobol-to-java
  - converter cobol para java
  - migrar mainframe
  - migrar COBOL
  - adabas para oracle
version: 1.0.0
author: Diego Nogueira
date: 2026-06-15
---


# graph-cobol-to-java

Convert COBOL + Adabas programs to Java 17 + Oracle using a deterministic pipeline (Knuth-Bendix confluence). Zero AI, zero randomness. Input: COBOL source + YAML config. Output: Java record + Oracle DDL.

## When to Use

- Migrating mainframe CICS COBOL programs to Java 17+
- Converting Adabas DML (FIND, READ, STORE, UPDATE, DELETE) to Oracle SQL
- Any COBOL online/batch program targeted for Java + Oracle
- The `_lifecycle.phase` is ANALYZE or DESIGN for a migration project

## Pipeline

```
COBOL source (.cbl / raw)
       │
       ▼
  CobolParser        → Universal IR (MainframeIRWithCursors)
       │               with data fields, procedures, cursors, ADABAS blocks
       │
       ├─── JavaEmitter          → .java (Java 17 record, br.com.correios.*)
       │                           91 fields, 94 methods, mainFlow()
       │
       └─── OracleDdlEmitter     → schema-oracle.sql (CREATE TABLE + INDEX)
                                   from fileMappings config
       │
       ▼
  JavaBuildValidator   → javac --release 17 (skips if JDK absent)
```

## Supported COBOL Constructs

| COBOL Construct | Java Equivalent |
|-----------------|-----------------|
| `MOVE A TO B` | `b = a;` (with type coercion) |
| `PERFORM para` | `para();` |
| `PERFORM VARYING...UNTIL` | `for (int i = from; i <= to; i++)` |
| `IF ... ELSE ... END-IF` | `if (...) { ... } else { ... }` |
| `EVALUATE ... WHEN` | `switch (...) { case ... }` |
| `INSPECT ... TALLYING` | `String.count()/replace()` |
| `INSPECT ... REPLACING` | `String.replace()` |
| `ADD / SUBTRACT / COMPUTE` | `+=` / `-=` / `=` |
| `CALL 'PROG' USING ...` | `progService.prog(...);` (stub if no source) |
| `EXEC CICS ADDRESS CWA/TWA` | `context = runtimeEnv.getCwa()/getTwa()` |
| `EXEC CICS LINK PROGRAM` | `programService.link("PROG", commarea)` |
| `EXEC CICS RETURN` | `return` (end of mainFlow) |
| `EXEC CICS ASSIGN ABCODE` | `String abendCode = runtimeEnv.getAbendCode()` |
| `EXEC SQL / EXEC ADABAS` | `PreparedStatement` + `ResultSet` (cursor-based) |
| ADABAS S1/S4 → cursor | `DECLARE CURSOR + OPEN` |
| ADABAS L1/L3 → FETCH | `SELECT * WHERE ISN = :pk` |
| ADABAS N1/N2 → INSERT | `INSERT INTO` |
| ADABAS A1/A4 → UPDATE | `UPDATE ... WHERE` |
| ADABAS E1/E4 → DELETE | `DELETE FROM ... WHERE` |
| ADABAS ET/BT → COMMIT/ROLLBACK | `conn.commit()` / `conn.rollback()` |

## Step-by-Step Conversion

### Step 1: ANALYZE — Understand the source

Read the COBOL source and identify:
- **PROGRAM-ID**: becomes Java class name
- **ADABAS CALLs**: which FNRs are accessed, what commands (S1, L1, N1, etc.)
- **CICS commands**: LINK, ADDRESS, RETURN, ASSIGN
- **Paragraphs**: become `private void` methods
- **COPYBOOKs**: data structures (WORKING-STORAGE, LINKAGE)

```bash
# Analyze construct frequency
grep -c "CALL 'ADABAS'" osb_/SER02220
grep -c "PERFORM" osb_/SER02220
grep -c "EXEC CICS" osb_/SER02220
```

### Step 2: DESIGN — Create YAML config

Create a config file mapping Adabas FNRs to Oracle tables:

```yaml
name: my-project
target: java-oracle

oracle:
  schema: MYSCHEMA
  tableCase: upper
  columnCase: upper

java:
  package: br.com.correios.myproject
  dtoStyle: record

adabasFiles:
  isnColumn: ISN
  isnType: NUMBER(10)

fileMappings:
  - fileNumber: 57
    adabasTable: A-0057SAB02
    oracleTable: MY_TABLE
    columnPrefix: ''
    columns:
      - name: FIELD-NAME
        picture: X(010)
        oracleType: VARCHAR2(10)
```

Key considerations for config:
- `fileNumber` must match the FNR in `MOVE +N TO WBD-FNR`
- `oracleTable` must be ≤30 chars (Oracle limit)
- `isMultiValue: true` → generates separate child table for MU/PE
- `superdescriptors` → generates `CREATE INDEX` for each

### Step 3: IMPLEMENT — Run conversion

**Single file:**
```typescript
import { convert } from './src/orchestrator.js';

const result = await convert('osb_/SER02220', {
  target: 'java-oracle',
  configPath: 'configs/osb-hc99.yaml',
  sourceLanguage: 'cobol',
});

console.log(result.artifacts['SER02220.java']);
console.log(result.artifacts['schema-oracle.sql']);
```

**Or via CLI script:**
```bash
npx tsx scripts/convert-osb-to-java-oracle.ts
```

### Step 4: VALIDATE — Check output

```bash
# Validate Java compiles (requires JDK 17+)
javac --release 17 osb_/java-oracle-output/SER02220.java

# Run pipeline tests
npx vitest tests/language-conversion/java/orchestratorJavaOracle.test.ts

# Check for TODOs/UNHANDLED
grep -i "TODO\|UNHANDLED" osb_/java-oracle-output/SER02220.java
```

### Step 5: Configure new scenarios

To convert a different COBOL program:

1. **Create config**: Copy `configs/osb-hc99.yaml` → `configs/my-project.yaml`
2. **Map FNRs**: Update `fileMappings` with the new program's Adabas files
3. **Set package**: Update `java.package` for the new project
4. **Place sources**: Copy COBOL + COPYBOOKs to the input directory
5. **Run**: Use the `convert()` function or modify the CLI script
6. **Iterate**: For each unsupported construct, extend the parser (see below)

## Extending the Parser

If a COBOL construct is not recognized, it appears as `UnparsedConstruct` in the IR. To add support:

1. **Add regex** in `src/parsers/cobol/procedure-parser.ts` (e.g., new `CONSTANT`)
2. **Add statement type** in `src/ir/schema.ts` if needed
3. **Add emitter** in `src/emitter/java-statement-emitter.ts`
4. **Add test** in `tests/language-conversion/java/`
5. **Run**: `npx vitest` — if tests pass, construct is now covered

## Known Patterns for Common Scenarios

### Online CICS program (like SER02220)
- `EXEC CICS ADDRESS CWA/TWA` → DI context injection
- `EXEC CICS LINK PROGRAM` → service call
- `EXEC CICS RETURN` → method return
- Copybooks for WCA, TWA, CWA → flattened record fields

### Batch program
- No CICS commands → simpler Java class
- FILE SECTION + OPEN/READ/WRITE/CLOSE → JDBC PreparedStatements
- JCL DD statements → Oracle connection config

### Natural → Java (intermediate COBOL)
- If the source is Natural, first convert Natural → COBOL
- Then COBOL → Java using this skill
- See `docs/natural-to-cobol-migration.md` for Natural→COBOL steps

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `[WARNING] config: Using default config` | Use absolute path for `configPath` |
| `No ADABAS file mappings found` | `fileMappings` may be empty — check config YAML |
| `Java build: N error(s) found` | Run `javac` manually to see compilation errors |
| `Success: false` with no errors | JDK not available — set `validate: false` or install JDK 17+ |
| Hyphenated field names in errors | COBOL `WS-CONT` not yet mapped to Java `wsCont` — known limitation |
| `TODO: stubbed` in Java output | External CALL with no available source (e.g., fonetizacao) |
| esbuild Transform error | May be a syntax error in TypeScript source — check for extra braces |

## Determinism Guarantee

The pipeline is 100% deterministic:
- Same COBOL source + same config → identical Java + identical DDL every run
- Verified by `golden-t0-java.test.ts` (double-run byte-equality)
- No AI/LLM, no random, no date-dependent output
- Based on Knuth-Bendix confluence (confluent rewriting system)

## Reference

- Pipeline docs: `docs/cobol-to-java-migration.md`
- Example config: `configs/osb-hc99.yaml`
- Example output: `osb_/java-oracle-output/`
- Test fixtures: `tests/fixtures/corpus/OSB/`
- Conversion script: `scripts/convert-osb-to-java-oracle.ts`
- mcp-graph RAG: `reference/adabas-direct-call-commands`, `reference/adabas-format-search-buffer-syntax`

## Economy

**Remember:** every implementation's output to the external agent must be JSON, so it can use `--select` to reduce output→input and close the agentic loop.
