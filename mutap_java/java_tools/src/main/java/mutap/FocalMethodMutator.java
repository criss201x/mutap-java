package mutap;

import com.github.javaparser.StaticJavaParser;
import com.github.javaparser.ast.CompilationUnit;
import com.github.javaparser.ast.body.MethodDeclaration;
import com.github.javaparser.ast.expr.BinaryExpr;
import com.github.javaparser.ast.expr.UnaryExpr;
import com.github.javaparser.printer.lexicalpreservation.LexicalPreservingPrinter;
import com.google.gson.GsonBuilder;

import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * One-operator-at-a-time mutant generator, scoped to a single focal method.
 *
 * Behavioral reference (not code): MuTAP uses MutPy as a diff generator and
 * reconstructs each mutant as an independent, executable file (see
 * docs/INFORME_ANALISIS_MuTAP.md §6, "MutPy como generador de diffs"). This tool
 * plays the same role for Java, since no off-the-shelf mutation engine gives us
 * both (a) the mutated source text for the augmented prompt (F4) and (b) trivial
 * per-mutant materialization the way our study needs -- see
 * PLAN_MIGRACION_MUTAP_EN_CHATTESTER.md §5.
 *
 * Design: two independent parses per mutant instead of clone()+revert. Pass 1
 * parses the file once (no lexical preservation) purely to enumerate mutation
 * sites in a stable, deterministic AST-walk order. Pass 2 re-parses the
 * UNMODIFIED file fresh for each site, sets up LexicalPreservingPrinter *before*
 * mutating so only the touched node's text changes, applies exactly one
 * mutation, and prints. Re-parsing per mutant is cheap for focal-method-sized
 * files and sidesteps JavaParser's clone()-vs-lexical-preservation pitfalls
 * entirely (see FASE_2_MUTANTES.md RF2-1).
 *
 * Usage: java -cp javatools.jar mutap.FocalMethodMutator <Focal.java> <methodNameOrSignature> <outDir>
 * Output: one mutant_<id>.java per mutant in <outDir>, and a JSON manifest on stdout.
 */
public final class FocalMethodMutator {

    private static final List<BinaryExpr.Operator> RELATIONAL = Arrays.asList(
            BinaryExpr.Operator.EQUALS, BinaryExpr.Operator.NOT_EQUALS,
            BinaryExpr.Operator.LESS, BinaryExpr.Operator.LESS_EQUALS,
            BinaryExpr.Operator.GREATER, BinaryExpr.Operator.GREATER_EQUALS
    );

    private enum Kind { BINARY, UNARY_NOT, UNARY_INCDEC }

    /** A single, fully-resolved mutation candidate. Immutable once discovered. */
    private static final class Site {
        Kind kind;
        int indexInList;          // position among same-kind nodes in the focal body, AST-walk order
        String operator;          // "ROR" | "LCR" | "COD" | "INC"
        int line;
        String original;
        String mutated;
        BinaryExpr.Operator binReplOp;
        UnaryExpr.Operator unaryReplOp;
    }

    public static void main(String[] args) throws IOException {
        if (args.length != 3) {
            System.err.println("usage: FocalMethodMutator <Focal.java> <methodNameOrSignature> <outDir>");
            System.exit(2);
            return;
        }
        File focalFile = new File(args[0]);
        String methodName = simpleName(args[1]);
        Path outDir = Paths.get(args[2]);
        Files.createDirectories(outDir);

        CompilationUnit cu = StaticJavaParser.parse(focalFile);
        MethodDeclaration focal = findMethod(cu, methodName);
        if (focal == null) {
            System.err.println("method not found: " + methodName + " in " + focalFile);
            System.exit(3);
            return;
        }
        if (!focal.getBody().isPresent()) {
            System.err.println("method has no body (abstract/interface?): " + methodName);
            System.exit(4);
            return;
        }

        List<Site> sites = discoverSites(focal);

        List<Map<String, Object>> manifest = new ArrayList<>();
        int seq = 0;
        for (Site site : sites) {
            seq++;
            String id = String.format("m%03d", seq);
            String mutatedSource = applyAndPrint(focalFile, methodName, site);
            String fileName = "mutant_" + id + ".java";
            Files.write(outDir.resolve(fileName), mutatedSource.getBytes(StandardCharsets.UTF_8));

            Map<String, Object> entry = new LinkedHashMap<>();
            entry.put("id", id);
            entry.put("operator", site.operator);
            entry.put("line", site.line);
            entry.put("original", site.original);
            entry.put("mutated", site.mutated);
            entry.put("file", fileName);
            entry.put("mutated_method_src", extractMethod(mutatedSource, methodName));
            manifest.add(entry);
        }

        System.out.println(new GsonBuilder().create().toJson(manifest));
    }

    // ---- Pass 1: enumerate sites on a clean, unmodified parse ----

    private static List<Site> discoverSites(MethodDeclaration focal) {
        List<Site> sites = new ArrayList<>();

        List<BinaryExpr> binaries = focal.getBody().get().findAll(BinaryExpr.class);
        for (int i = 0; i < binaries.size(); i++) {
            BinaryExpr be = binaries.get(i);
            BinaryExpr.Operator op = be.getOperator();
            if (RELATIONAL.contains(op)) {
                for (BinaryExpr.Operator repl : RELATIONAL) {
                    if (repl == op) continue;
                    sites.add(binarySite(i, "ROR", be, repl));
                }
            } else if (op == BinaryExpr.Operator.AND || op == BinaryExpr.Operator.OR) {
                BinaryExpr.Operator repl = (op == BinaryExpr.Operator.AND) ? BinaryExpr.Operator.OR : BinaryExpr.Operator.AND;
                sites.add(binarySite(i, "LCR", be, repl));
            }
        }

        List<UnaryExpr> unaries = focal.getBody().get().findAll(UnaryExpr.class);
        for (int i = 0; i < unaries.size(); i++) {
            UnaryExpr ue = unaries.get(i);
            UnaryExpr.Operator op = ue.getOperator();
            if (op == UnaryExpr.Operator.LOGICAL_COMPLEMENT) {
                Site s = new Site();
                s.kind = Kind.UNARY_NOT;
                s.indexInList = i;
                s.operator = "COD";
                s.line = line(ue);
                s.original = ue.toString();
                s.mutated = ue.getExpression().toString();
                sites.add(s);
            } else if (op == UnaryExpr.Operator.POSTFIX_INCREMENT || op == UnaryExpr.Operator.PREFIX_INCREMENT) {
                boolean postfix = op == UnaryExpr.Operator.POSTFIX_INCREMENT;
                UnaryExpr.Operator repl = postfix ? UnaryExpr.Operator.POSTFIX_DECREMENT : UnaryExpr.Operator.PREFIX_DECREMENT;
                Site s = new Site();
                s.kind = Kind.UNARY_INCDEC;
                s.indexInList = i;
                s.operator = "INC";
                s.line = line(ue);
                s.original = ue.toString();
                s.mutated = postfix
                        ? ue.getExpression().toString() + repl.asString()
                        : repl.asString() + ue.getExpression().toString();
                s.unaryReplOp = repl;
                sites.add(s);
            }
        }

        return sites;
    }

    private static Site binarySite(int index, String operatorName, BinaryExpr be, BinaryExpr.Operator repl) {
        Site s = new Site();
        s.kind = Kind.BINARY;
        s.indexInList = index;
        s.operator = operatorName;
        s.line = line(be);
        s.original = be.toString();
        s.mutated = be.getLeft().toString() + " " + repl.asString() + " " + be.getRight().toString();
        s.binReplOp = repl;
        return s;
    }

    private static int line(com.github.javaparser.ast.Node node) {
        return node.getBegin().map(p -> p.line).orElse(-1);
    }

    // ---- Pass 2: fresh re-parse per site, one isolated mutation, lexical-preserving print ----

    private static String applyAndPrint(File focalFile, String methodName, Site site) throws IOException {
        CompilationUnit cu = StaticJavaParser.parse(focalFile);
        LexicalPreservingPrinter.setup(cu);
        MethodDeclaration focal = findMethod(cu, methodName);

        switch (site.kind) {
            case BINARY: {
                BinaryExpr target = focal.getBody().get().findAll(BinaryExpr.class).get(site.indexInList);
                target.setOperator(site.binReplOp);
                break;
            }
            case UNARY_NOT: {
                UnaryExpr target = focal.getBody().get().findAll(UnaryExpr.class).get(site.indexInList);
                target.replace(target.getExpression().clone());
                break;
            }
            case UNARY_INCDEC: {
                UnaryExpr target = focal.getBody().get().findAll(UnaryExpr.class).get(site.indexInList);
                target.setOperator(site.unaryReplOp);
                break;
            }
        }

        return LexicalPreservingPrinter.print(cu);
    }

    // ---- helpers ----

    private static MethodDeclaration findMethod(CompilationUnit cu, String simpleName) {
        List<MethodDeclaration> matches = cu.findAll(MethodDeclaration.class).stream()
                .filter(m -> m.getNameAsString().equals(simpleName))
                .collect(Collectors.toList());
        return matches.isEmpty() ? null : matches.get(0);
    }

    private static String simpleName(String nameOrSignature) {
        int paren = nameOrSignature.indexOf('(');
        return (paren >= 0 ? nameOrSignature.substring(0, paren) : nameOrSignature).trim();
    }

    /** Pretty-printed source of the (already mutated) focal method, for the F4 prompt. */
    private static String extractMethod(String mutatedSource, String methodName) {
        CompilationUnit cu = StaticJavaParser.parse(mutatedSource);
        MethodDeclaration m = findMethod(cu, methodName);
        return m == null ? "" : m.toString();
    }

    private FocalMethodMutator() {}
}
