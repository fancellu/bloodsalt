import java.io.File;
import java.util.ArrayList;
import java.util.List;
import net.sf.saxon.s9api.*;

/** One document in, several files out: xsl:result-document. The same as site.blood. */
class Site {
    public static void main(String[] args) throws SaxonApiException {
        File out = new File("build/examples/out/site-java").getAbsoluteFile();
        Processor saxon = new Processor(false);
        XsltExecutable compiled = saxon.newXsltCompiler().compile(new File("examples/sheets/site.xsl"));
        XdmNode doc = saxon.newDocumentBuilder().build(new File("examples/data/books.xml"));
        Xslt30Transformer t = compiled.load30();
        t.setGlobalContextItem(doc);
        // `href` in the stylesheet starts from here.
        File index = new File(out, "index.html");
        t.setBaseOutputURI(index.toURI().toString());

        List<File> files = new ArrayList<>(List.of(index));
        // Without this, Saxon writes them itself, wherever `href` says.
        t.setResultDocumentHandler(uri -> {
            File file = new File(uri);
            if (!file.toPath().normalize().startsWith(out.toPath())) throw new IllegalArgumentException("will not write to " + uri);
            file.getParentFile().mkdirs();
            files.add(file);
            // Not `t.newSerializer(file)`: that also moves the place where the next `href` starts.
            return saxon.newSerializer(file);
        });
        out.mkdirs();
        t.applyTemplates(doc, t.newSerializer(index));
        System.out.println("In build/examples/out:");
        for (File f : files) System.out.println("app:/site-java/" + out.toPath().relativize(f.toPath()).toString().replace('\\', '/'));
    }
}
