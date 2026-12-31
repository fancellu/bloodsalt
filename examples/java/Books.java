import java.io.File;
import java.util.Map;
import java.util.List;
import net.sf.saxon.s9api.*;

/** Files and parameters: XML to HTML. The same as books.blood. */
class Books {
    public static void main(String[] args) throws SaxonApiException {
        Processor saxon = new Processor(false);
        // Saxon reads whatever a stylesheet asks for, unless you give it a ResourceResolver of your own.
        XsltExecutable compiled = saxon.newXsltCompiler().compile(new File("examples/sheets/books.xsl"));
        XdmNode doc = saxon.newDocumentBuilder().build(new File("examples/data/books.xml"));
        Xslt30Transformer t = compiled.load30();
        t.setGlobalContextItem(doc);
        t.setStylesheetParameters(Map.of(
            new QName("title"), new XdmAtomicValue("Old & red", ItemType.UNTYPED_ATOMIC),
            new QName("genres"), XdmValue.makeSequence(List.of("horror", "science"))));
        t.applyTemplates(doc, t.newSerializer(System.out));
    }
}
