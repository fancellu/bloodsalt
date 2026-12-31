import java.io.File;
import java.io.StringWriter;
import net.sf.saxon.s9api.*;

/** FpML 5.14: the payments of an interest rate swap. The same as swap.blood. */
class Swap {
    // Runs the stylesheet on the trade, starting in a mode: null is the default one.
    static void transform(XsltExecutable swap, XdmNode trade, String mode, Serializer out) throws SaxonApiException {
        Xslt30Transformer t = swap.load30();
        t.setGlobalContextItem(trade);
        if (mode != null) t.setInitialMode(new QName(mode));
        t.applyTemplates(trade, out);
    }

    public static void main(String[] args) throws SaxonApiException {
        Processor saxon = new Processor(false);
        // Compiled once, for two runs.
        XsltExecutable swap = saxon.newXsltCompiler().compile(new File("examples/sheets/swap.xsl"));
        XdmNode trade = saxon.newDocumentBuilder().build(new File("examples/data/swap.xml"));
        transform(swap, trade, null, saxon.newSerializer(new File("build/examples/out/swap-java.html")));
        StringWriter csv = new StringWriter();
        transform(swap, trade, "csv", saxon.newSerializer(csv));
        System.out.println(csv + "\nIn build/examples/out: app:/swap-java.html");
    }
}
