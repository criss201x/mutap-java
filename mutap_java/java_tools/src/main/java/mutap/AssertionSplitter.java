package mutap;

import com.github.javaparser.StaticJavaParser;
import com.github.javaparser.ast.body.MethodDeclaration;
import com.github.javaparser.ast.expr.MethodCallExpr;
import com.github.javaparser.ast.stmt.Statement;
import com.google.gson.GsonBuilder;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Splits one @Test method into a probe per assertion statement: each probe is
 * (the non-assertion statements preceding assertion i, as shared prefix/setup)
 * + (assertion i alone), so it can be evaluated in isolation against the PUT.
 *
 * Behavioral reference: MuTAP's IntendedBehaviorFixer runs every assertion
 * individually in its own subprocess (docs/INFORME_ANALISIS_MuTAP.md §6,
 * "Intended Behavior Repair, mecanica exacta"). Here all probes are packed as
 * separate @Test methods and evaluated together in ONE Surefire run via F1's
 * arnes (FASE_3_REPARACION.md D3.2) -- one process instead of N.
 *
 * Operates on a single method declaration snippet (not a whole .java file):
 * takes exactly what shell.py already knows how to inject via its //TOFILL
 * marker, so behavior_repair.py can assemble every probe into one throwaway
 * JUnit class using the SAME mechanism F1/F2 already use, with no new file-I/O
 * contract of its own.
 *
 * Usage: java -cp javatools.jar mutap.AssertionSplitter <method.java>
 * Output: JSON manifest on stdout, one entry per assertion, in statement order:
 *   {index, kind, assertion_src, probe_method, probe_src}
 */
public final class AssertionSplitter {

    public static void main(String[] args) throws IOException {
        if (args.length != 1) {
            System.err.println("usage: AssertionSplitter <method.java>");
            System.exit(2);
            return;
        }

        String source = new String(Files.readAllBytes(Paths.get(args[0])), StandardCharsets.UTF_8);
        MethodDeclaration method = StaticJavaParser.parseMethodDeclaration(source);
        List<Statement> statements = method.getBody()
                .orElseThrow(() -> new IllegalArgumentException("method has no body"))
                .getStatements();

        List<Statement> prefix = new ArrayList<>();
        List<Map<String, Object>> manifest = new ArrayList<>();
        int index = 0;

        for (Statement stmt : statements) {
            MethodCallExpr call = AssertionKinds.assertionCall(stmt);
            if (call == null) {
                prefix.add(stmt);
                continue;
            }

            String probeMethod = method.getNameAsString() + "_probe_" + index;
            Map<String, Object> entry = new LinkedHashMap<>();
            entry.put("index", index);
            entry.put("kind", AssertionKinds.kindOf(call.getNameAsString()));
            entry.put("assertion_src", stmt.toString());
            entry.put("probe_method", probeMethod);
            entry.put("probe_src", buildProbe(probeMethod, prefix, stmt));
            manifest.add(entry);
            index++;
        }

        System.out.println(new GsonBuilder().create().toJson(manifest));
    }

    private static String buildProbe(String probeMethod, List<Statement> prefix, Statement assertionStmt) {
        StringBuilder body = new StringBuilder();
        for (Statement s : prefix) {
            body.append("        ").append(s).append("\n");
        }
        body.append("        ").append(assertionStmt).append("\n");

        return "    @Test\n"
                + "    public void " + probeMethod + "() {\n"
                + body
                + "    }\n";
    }

    private AssertionSplitter() {}
}
