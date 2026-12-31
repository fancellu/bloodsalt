import java.io.File;
import java.io.StringWriter;
import net.sf.saxon.s9api.*;

/** FpML 5.14: the payments of an interest rate swap. The same as swap.blood. */
class Swap {
    // Runs the stylesheet on the trade, starting in a mode: null is the default one.
    static void transform(String mode, Processor saxon, Serializer out) throws SaxonApiException {
        XdmNode doc = saxon.newDocumentBuilder().build(new File("examples/data/swap.xml"));
        Xslt30Transformer t = saxon.newXsltCompiler().compile(new File("examples/sheets/swap.xsl")).load30();
        t.setGlobalContextItem(doc);
        if (mode != null) t.setInitialMode(new QName(mode));
        t.applyTemplates(doc, out);
    }

    public static void main(String[] args) throws SaxonApiException {
        Processor saxon = new Processor(false);
        transform(null, saxon, saxon.newSerializer(new File("build/examples/out/swap-java.html")));
        StringWriter csv = new StringWriter();
        transform("csv", saxon, saxon.newSerializer(csv));
        System.out.println(csv + "\nIn build/examples/out: app:/swap-java.html");
    }
}
