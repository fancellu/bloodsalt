import java.io.File;
import java.util.ArrayList;
import java.util.List;
import net.sf.saxon.s9api.*;

/** XPath without a stylesheet, and its values in Java. The same as xpath.blood. */
class Xpath {
    record Book(String title, long year, double price) {}

    // The books as records: one expression finds them, the others start from each.
    static List<Book> readBooks(XPathCompiler xpath, XdmNode doc) throws SaxonApiException {
        List<Book> list = new ArrayList<>();
        for (XdmItem item : xpath.evaluate("//book", doc)) {
            String title = xpath.evaluateSingle("title", item).getStringValue();
            long year = ((XdmAtomicValue) xpath.evaluateSingle("xs:integer(year)", item)).getLongValue();
            double price = ((XdmAtomicValue) xpath.evaluateSingle("number(price)", item)).getDoubleValue();
            list.add(new Book(title, year, price));
        }
        return list;
    }

    public static void main(String[] args) throws SaxonApiException {
        Processor saxon = new Processor(false);
        XPathCompiler xpath = saxon.newXPathCompiler();
        // Saxon wants to be told about the usual prefixes too.
        xpath.declareNamespace("xs", "http://www.w3.org/2001/XMLSchema");
        System.out.println("sum: " + xpath.evaluateSingle("sum(1 to 10)", null));

        XdmNode doc = saxon.newDocumentBuilder().build(new File("examples/data/books.xml"));
        System.out.println("oldest: " + xpath.evaluateSingle("//book[year = min(//year)]/title", doc).getStringValue());

        double total = 0;
        for (Book b : readBooks(xpath, doc)) {
            System.out.println("  " + b.year() + "  " + b.title());
            total += b.price();
        }
        System.out.println("all together: " + total);

        xpath.declareNamespace("my", "urn:mine");
        XPathSelector letters = xpath.compile("string-length(.) || ' letters'").load();
        for (String word : List.of("blood", "salt")) {
            letters.setContextItem(new XdmAtomicValue(word));
            System.out.println(word + ": " + letters.evaluateSingle());
        }

        // Values of your own are variables. They need a compiler of their own, as all its expressions want the value.
        XPathCompiler withMax = saxon.newXPathCompiler();
        withMax.declareVariable(new QName("max"));
        XPathSelector cheap = withMax.compile("//book[price < $max]/title").load();
        cheap.setContextItem(doc);
        cheap.setVariable(new QName("max"), new XdmAtomicValue(9.0));
        for (XdmItem t : cheap) System.out.println("cheap: " + t.getStringValue());

        xpath.declareNamespace("map", "http://www.w3.org/2005/xpath-functions/map");
        XdmValue any = xpath.evaluate("map { 'genres': array { distinct-values(//@genre) }, 'n': count(//book) }", doc);
        Serializer adaptive = saxon.newSerializer(System.out);
        adaptive.setOutputProperty(Serializer.Property.METHOD, "adaptive");
        adaptive.serializeXdmValue(any);
        System.out.println();
    }
}
