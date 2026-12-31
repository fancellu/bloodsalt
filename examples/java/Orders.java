import java.io.File;
import java.util.List;
import java.util.Map;
import net.sf.saxon.s9api.*;

/** Records of your own into a stylesheet, as maps and arrays. The same as orders.blood. */
class Orders {
    record Line(String book, long copies) {}
    record Order(long id, String customer, boolean express, List<Line> lines) {}

    // An order as the map that json-doc would make of it.
    static XdmMap orderItem(Order o) {
        XdmArray lines = new XdmArray();
        for (Line l : o.lines()) lines = lines.addMember(XdmMap.makeMap(Map.of("book", l.book(), "copies", l.copies())));
        return XdmMap.makeMap(Map.of("id", o.id(), "customer", o.customer(), "express", o.express()))
            .put(new XdmAtomicValue("lines"), lines);
    }

    public static void main(String[] args) throws SaxonApiException {
        List<Order> orders = List.of(
            new Order(7, "Lucy Westenra", false, List.of(new Line("b2", 1))),
            new Order(8, "Quincey Morris", true, List.of(new Line("b1", 3), new Line("b5", 1))));
        XdmArray all = new XdmArray();
        for (Order o : orders) all = all.addMember(orderItem(o));

        Processor saxon = new Processor(false);
        Xslt30Transformer t = saxon.newXsltCompiler().compile(new File("examples/sheets/orders.xsl")).load30();
        t.setStylesheetParameters(Map.of(new QName("orders"), all));
        t.callTemplate(null, t.newSerializer(System.out));
    }
}
