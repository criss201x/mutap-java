package mutap;

import com.github.javaparser.StaticJavaParser;
import com.github.javaparser.ast.body.MethodDeclaration;
import com.github.javaparser.ast.expr.BooleanLiteralExpr;
import com.github.javaparser.ast.expr.CharLiteralExpr;
import com.github.javaparser.ast.expr.Expression;
import com.github.javaparser.ast.expr.IntegerLiteralExpr;
import com.github.javaparser.ast.expr.MethodCallExpr;
import com.github.javaparser.ast.expr.StringLiteralExpr;
import com.github.javaparser.ast.stmt.Statement;
import com.github.javaparser.printer.lexicalpreservation.LexicalPreservingPrinter;
import com.google.gson.Gson;
import com.google.gson.reflect.TypeToken;

import java.io.IOException;
import java.lang.reflect.Type;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * Reconstructs a @Test method by applying a repair plan to its assertion
 * statements, walking them with the EXACT SAME predicate as AssertionSplitter
 * (AssertionKinds.assertionCall) so plan index i always refers to the same
 * statement the splitter meant (see FASE_3_REPARACION.md RF3-2).
 *
 * Actions:
 *   KEEP    -- leave the statement unchanged
 *   FLIP    -- assertTrue &lt;-&gt; assertFalse (swap the call name)
 *   REWRITE -- replace the first argument (the expected literal) with a new
 *              literal of the SAME Java type, parsed from "new_value"
 *   DISCARD -- remove the statement entirely
 *
 * Behavioral reference: MuTAP's IntendedBehaviorFixer (FASE_3_REPARACION.md §5).
 *
 * Usage: java -cp javatools.jar mutap.AssertionRepairer <method.java> <plan.json>
 * Output: the repaired method source on stdout, printed with
 * LexicalPreservingPrinter -- untouched statements keep their original
 * formatting byte-for-byte; only touched ones change (same fidelity property as
 * FocalMethodMutator in F2).
 */
public final class AssertionRepairer {

    public static void main(String[] args) throws IOException {
        if (args.length != 2) {
            System.err.println("usage: AssertionRepairer <method.java> <plan.json>");
            System.exit(2);
            return;
        }

        String source = new String(Files.readAllBytes(Paths.get(args[0])), StandardCharsets.UTF_8);
        String planJson = new String(Files.readAllBytes(Paths.get(args[1])), StandardCharsets.UTF_8);

        MethodDeclaration method = StaticJavaParser.parseMethodDeclaration(source);
        LexicalPreservingPrinter.setup(method);

        Type listType = new TypeToken<List<Map<String, Object>>>() {}.getType();
        List<Map<String, Object>> plan = new Gson().fromJson(planJson, listType);

        List<Statement> statements = method.getBody()
                .orElseThrow(() -> new IllegalArgumentException("method has no body"))
                .getStatements();

        int assertionIndex = 0;
        // Snapshot the list: DISCARD removes statements from the live body while
        // we're iterating over what assertions it originally contained.
        for (Statement stmt : new ArrayList<>(statements)) {
            MethodCallExpr call = AssertionKinds.assertionCall(stmt);
            if (call == null) continue;

            Map<String, Object> entry = findPlanEntry(plan, assertionIndex);
            assertionIndex++;
            if (entry == null) {
                throw new IllegalArgumentException("no plan entry for assertion index " + (assertionIndex - 1));
            }

            String action = (String) entry.get("action");
            switch (action) {
                case "KEEP":
                    break;
                case "FLIP":
                    flip(call);
                    break;
                case "REWRITE":
                    rewrite(call, (String) entry.get("new_value"));
                    break;
                case "DISCARD":
                    stmt.remove();
                    break;
                default:
                    throw new IllegalArgumentException("unknown action: " + action);
            }
        }

        System.out.println(LexicalPreservingPrinter.print(method));
    }

    private static Map<String, Object> findPlanEntry(List<Map<String, Object>> plan, int index) {
        for (Map<String, Object> e : plan) {
            if (((Number) e.get("index")).intValue() == index) return e;
        }
        return null;
    }

    private static void flip(MethodCallExpr call) {
        String name = call.getNameAsString();
        if (name.equals("assertTrue")) call.setName("assertFalse");
        else if (name.equals("assertFalse")) call.setName("assertTrue");
        else throw new IllegalArgumentException("FLIP only applies to assertTrue/assertFalse, got: " + name);
    }

    private static void rewrite(MethodCallExpr call, String newValue) {
        if (call.getArguments().isEmpty()) {
            throw new IllegalArgumentException("REWRITE target has no arguments: " + call);
        }
        Expression original = call.getArgument(0);
        call.getArguments().set(0, literalLike(original, newValue));
    }

    /** A new literal of the SAME concrete type as `original`, so the rewritten
     * assertion stays well-typed (the convention this study follows, matching
     * MuTAP: the FIRST argument of assertEquals is the expected literal). */
    private static Expression literalLike(Expression original, String newValue) {
        if (original.isBooleanLiteralExpr()) {
            return new BooleanLiteralExpr(Boolean.parseBoolean(newValue));
        }
        if (original.isIntegerLiteralExpr()) {
            return new IntegerLiteralExpr(newValue);
        }
        if (original.isCharLiteralExpr()) {
            return new CharLiteralExpr(newValue.charAt(0));
        }
        if (original.isStringLiteralExpr()) {
            return new StringLiteralExpr(newValue);
        }
        // Unreachable when the plan comes from the splitter, which now classifies
        // such an assertion as EQUALS_NONLITERAL and gets DISCARD instead. Kept as
        // an invariant: reaching it means the two tools have diverged on what is
        // rewritable, which is the failure RF3-2 exists to prevent.
        throw new IllegalArgumentException(
                "REWRITE unsupported for literal type: " + original.getClass().getSimpleName()
                        + " -- splitter and repairer disagree on rewritability (RF3-2)");
    }

    private AssertionRepairer() {}
}
