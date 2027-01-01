import java.io.File;
import java.math.BigDecimal;
import net.sf.saxon.s9api.*;

/** An XQuery in a text, and its answers as values. The same as xquery.blood. */
class Xquery {
    static final String SHELVES = """
        declare variable $max as xs:decimal external := 1000;
        for $b in //book
        where $b/price <= $max
        group by $genre := string($b/@genre)
        order by count($b) descending, $genre
        return map { "genre": $genre, "books": count($b), "total": sum($b/price ! xs:decimal(.)) }
        """;

    public static void main(String[] args) throws SaxonApiException {
        Processor saxon = new Processor(false);
        XQueryEvaluator q = saxon.newXQueryCompiler().compile(SHELVES).load();
        q.setContextItem(saxon.newDocumentBuilder().build(new File("examples/data/books.xml")));
        q.setExternalVariable(new QName("max"), new XdmAtomicValue(new BigDecimal("25")));
        for (XdmItem item : q) {
            XdmMap shelf = (XdmMap) item;
            System.out.println(shelf.get("genre") + ": " + shelf.get("books") + " for " + ((XdmAtomicValue) shelf.get("total").itemAt(0)).getDoubleValue());
        }
    }
}
