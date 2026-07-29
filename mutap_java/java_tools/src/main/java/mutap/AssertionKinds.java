package mutap;

import com.github.javaparser.ast.expr.Expression;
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

    /**
     * Kind of an assertion CALL, which for assertEquals depends on more than the
     * name. REWRITE replaces the expected argument with a literal of the same
     * concrete type, so it is only applicable when that argument IS such a
     * literal. When it is something else -- {@code Integer.MAX_VALUE},
     * {@code Fraction.ZERO}, a constructor call -- the assertion is a perfectly
     * ordinary assertEquals that simply cannot be repaired that way.
     *
     * <p>Classifying it here rather than discovering it at repair time is what
     * keeps the failure visible instead of fatal: F7's grid lost 18 cells across
     * four subjects to an IllegalArgumentException thrown from the repairer,
     * which killed the whole run. The policy in behavior_repair.decide_action
     * maps this kind to DISCARD, so the assertion is dropped and SAID to be
     * dropped, the graceful degradation of D4.4.
     */
    static String kindOf(MethodCallExpr call) {
        String kind = kindOf(call.getNameAsString());
        if (kind.equals("EQUALS")
                && (call.getArguments().isEmpty() || !isRewritableLiteral(call.getArgument(0)))) {
            return "EQUALS_NONLITERAL";
        }
        return kind;
    }

    /** Whether REWRITE can rebuild this expected value as a literal of its own
     * type. Single source of truth, shared with AssertionRepairer.literalLike:
     * if the two disagreed, one would classify what the other cannot repair. */
    static boolean isRewritableLiteral(Expression expr) {
        return expr.isBooleanLiteralExpr()
                || expr.isIntegerLiteralExpr()
                || expr.isCharLiteralExpr()
                || expr.isStringLiteralExpr();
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
