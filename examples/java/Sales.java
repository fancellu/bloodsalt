import java.io.File;
import net.sf.saxon.s9api.*;

/** CSV to JSON, and the map in Java. The same as sales.blood. */
class Sales {
    public static void main(String[] args) throws SaxonApiException {
        Processor saxon = new Processor(false);
        Xslt30Transformer t = saxon.newXsltCompiler().compile(new File("examples/sheets/sales.xsl")).load30();
        // No name means xsl:initial-template.
        XdmValue result = t.callTemplate(null);
        t.newSerializer(System.out).serializeXdmValue(result);
        System.out.println("\n");

        XdmMap map = (XdmMap) result.itemAt(0);
        for (XdmValue member : ((XdmArray) map.get("books")).asList()) {
            XdmMap book = (XdmMap) member;
            System.out.println(book.get("revenue") + " from " + book.get("title"));
        }
    }
}
