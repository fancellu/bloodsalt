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

    // The titles of the books that cost less. The price is a variable, never a part of the text.
    static XdmValue cheaper(Processor saxon, XdmNode doc, double max) throws SaxonApiException {
        XPathCompiler xpath = saxon.newXPathCompiler();
        xpath.declareVariable(new QName("max"));
        XPathSelector s = xpath.compile("//book[price < $max]/string(title)").load();
        s.setContextItem(doc);
        s.setVariable(new QName("max"), new XdmAtomicValue(max));
        return s.evaluate();
    }

    // Any value as text, whatever it is.
    static String show(Processor saxon, XdmValue v) throws SaxonApiException {
        Serializer adaptive = saxon.newSerializer();
        adaptive.setOutputProperty(Serializer.Property.METHOD, "adaptive");
        return adaptive.serializeToString(v);
    }

    public static void main(String[] args) throws SaxonApiException {
        Processor saxon = new Processor(false);
        XPathCompiler xpath = saxon.newXPathCompiler();
        // Saxon wants to be told about the usual prefixes too.
        xpath.declareNamespace("xs", "http://www.w3.org/2001/XMLSchema");
        System.out.println("sum: " + xpath.evaluateSingle("sum(1 to 10)", null));

        XdmNode doc = saxon.newDocumentBuilder().build(new File("examples/data/books.xml"));
        double total = 0;
        for (Book b : readBooks(xpath, doc)) {
            System.out.println(b.year() + "  " + b.title());
            total += b.price();
        }
        System.out.println("all together: " + total);
        System.out.println("cheap: " + show(saxon, cheaper(saxon, doc, 9.0)));
        System.out.println("genres: " + show(saxon, xpath.evaluate("array { distinct-values(//@genre) }", doc)));
    }
}
