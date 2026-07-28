package mutap;

import com.github.javaparser.StaticJavaParser;
import com.github.javaparser.ast.CompilationUnit;
import com.github.javaparser.ast.body.ClassOrInterfaceDeclaration;
import com.github.javaparser.ast.body.MethodDeclaration;
import com.github.javaparser.ast.body.Parameter;
import com.google.gson.GsonBuilder;

import java.io.File;
import java.util.ArrayList;
import java.util.List;

/**
 * Lists the candidate focal methods of a Java source file as JSON.
 *
 * <p>Exists because F7's subject pool moved to projects checked out from
 * Defects4J's repositories, which -- unlike the ChatTester subjects -- come with
 * no RepoData describing their focal methods. Everything {@code
 * subject.FocalMethodEntry} needs (package, signature, body, staticness) is
 * already in the source, so it is read from there with the same JavaParser the
 * mutator uses rather than curated by hand.
 *
 * <p>Only public methods with a body are emitted: an abstract or interface
 * method has nothing to mutate, and a non-public one cannot be called from the
 * injected test class even though that class shares the focal package.
 *
 * <p>Usage: {@code java -cp javatools.jar mutap.FocalMethodLister <File.java>}
 */
public final class FocalMethodLister {

    /** One candidate focal method. Field names match FocalMethodEntry's. */
    static final class Entry {
        String package_name;
        String class_name;
        String method_name;
        String method_statement;
        String method_body;
        boolean is_static;
        int n_params;
        String return_type;
        List<String> param_types = new ArrayList<>();
    }

    public static void main(String[] args) throws Exception {
        if (args.length < 1) {
            System.err.println("usage: FocalMethodLister <File.java>");
            System.exit(2);
        }
        CompilationUnit cu = StaticJavaParser.parse(new File(args[0]));
        String pkg = cu.getPackageDeclaration().map(p -> p.getNameAsString()).orElse("");

        List<Entry> out = new ArrayList<>();
        for (ClassOrInterfaceDeclaration type : cu.findAll(ClassOrInterfaceDeclaration.class)) {
            if (type.isInterface()) {
                continue;
            }
            for (MethodDeclaration m : type.getMethods()) {
                if (!m.isPublic() || !m.getBody().isPresent()) {
                    continue;
                }
                Entry e = new Entry();
                e.package_name = pkg;
                e.class_name = type.getNameAsString();
                e.method_name = m.getNameAsString();
                e.method_statement = statementOf(m);
                // The declaration as written, which is exactly what the prompt
                // shows as "# Focal method" and what the mutator is pointed at.
                e.method_body = m.toString();
                e.is_static = m.isStatic();
                e.n_params = m.getParameters().size();
                e.return_type = m.getType().asString();
                for (Parameter p : m.getParameters()) {
                    e.param_types.add(p.getType().asString());
                }
                out.add(e);
            }
        }
        System.out.println(new GsonBuilder().create().toJson(out));
    }

    /**
     * The signature in the shape the rest of the harness uses, e.g.
     * {@code isNumber(String s)} -- name plus parenthesised parameters, matching
     * RepoData's Method_statement so both subject sources are interchangeable.
     */
    private static String statementOf(MethodDeclaration m) {
        StringBuilder sb = new StringBuilder(m.getNameAsString()).append("(");
        for (int i = 0; i < m.getParameters().size(); i++) {
            Parameter p = m.getParameter(i);
            if (i > 0) {
                sb.append(", ");
            }
            sb.append(p.getType().asString()).append(" ").append(p.getNameAsString());
        }
        return sb.append(")").toString();
    }

    private FocalMethodLister() {
    }
}
