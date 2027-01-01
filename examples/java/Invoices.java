import java.io.File;
import java.io.IOException;
import java.math.BigDecimal;
import net.sf.saxon.s9api.*;

/** An XQuery in a file, with a module. The same as invoices.blood. */
class Invoices {
    public static void main(String[] args) throws SaxonApiException, IOException {
        Processor saxon = new Processor(false);
        XQueryEvaluator q = saxon.newXQueryCompiler().compile(new File("examples/xqueries/invoices.xq")).load();
        q.setContextItem(saxon.newDocumentBuilder().build(new File("examples/data/books.xml")));
        q.setExternalVariable(new QName("free-from"), new XdmAtomicValue(new BigDecimal("80")));
        Serializer out = saxon.newSerializer(System.out);
        q.run(out);
    }
}
