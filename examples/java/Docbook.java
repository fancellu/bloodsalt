import java.io.File;
import java.util.Map;
import net.sf.saxon.s9api.*;

/** A big stylesheet that others wrote: DocBook. The same as docbook.blood. */
class Docbook {
    public static void main(String[] args) throws SaxonApiException {
        Processor saxon = new Processor(false);
        XdmNode article = saxon.newDocumentBuilder().build(new File("examples/data/article.xml"));
        Xslt30Transformer t = saxon.newXsltCompiler().compile(new File("examples/docbook/html/docbook.xsl")).load30();
        t.setGlobalContextItem(article);
        t.setStylesheetParameters(Map.of(
            new QName("section.autolabel"), new XdmAtomicValue(1),
            new QName("generate.consistent.ids"), new XdmAtomicValue(1)));
        t.applyTemplates(article, t.newSerializer(System.out));
    }
}
