package mutap;

import com.github.javaparser.ast.expr.MethodCallExpr;
import com.github.javaparser.ast.stmt.Statement;

import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;

/**
 * Single source of truth for what counts as a JUnit4 assertion statement,
 * shared by AssertionSplitter and AssertionRepairer so their independent
 * traversals of the same method can never silently diverge on which statements
 * are assertions (see FASE_3_REPARACION.md RF3-2: the two tools MUST enumerate
 * assertions in the same order, since the repair plan refers to them by index).
 */
final class AssertionKinds {

    static final Set<String> NAMES = new HashSet<>(Arrays.asList(
            "assertTrue", "assertFalse", "assertEquals", "assertNull",
            "assertNotNull", "assertSame", "assertArrayEquals", "fail"
    ));

    static String kindOf(String assertionName) {
        switch (assertionName) {
            case "assertTrue": return "TRUE";
            case "assertFalse": return "FALSE";
            case "assertEquals": return "EQUALS";
            default: return "OTHER";
        }
    }

    /** The assertion call `stmt` makes, or null if `stmt` isn't a bare call to
     * one of NAMES (setup/declaration statements, or calls to other methods). */
    static MethodCallExpr assertionCall(Statement stmt) {
        if (!stmt.isExpressionStmt()) return null;
        if (!stmt.asExpressionStmt().getExpression().isMethodCallExpr()) return null;
        MethodCallExpr call = stmt.asExpressionStmt().getExpression().asMethodCallExpr();
        return NAMES.contains(call.getNameAsString()) ? call : null;
    }

    private AssertionKinds() {}
}
