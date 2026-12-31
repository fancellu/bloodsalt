import java.io.File;
import java.math.BigDecimal;
import net.sf.saxon.s9api.*;

/** A stylesheet as a library: Java calls its functions. The same as prices.blood. */
class Prices {
    // Calls `p:total`. What is compiled can be used many times, also by several threads. `load30` is for one run.
    static String total(XsltExecutable rules, String price, long copies, String country) throws SaxonApiException {
        XdmValue[] args = { new XdmAtomicValue(new BigDecimal(price)), new XdmAtomicValue(copies), new XdmAtomicValue(country) };
        Xslt30Transformer t = rules.load30();
        // Saxon also tells standard error, unless there is somebody else to tell.
        t.setErrorReporter(e -> {});
        return t.callFunction(new QName("urn:example:prices", "total"), args).toString();
    }

    public static void main(String[] args) throws SaxonApiException {
        XsltExecutable rules = new Processor(false).newXsltCompiler().compile(new File("examples/sheets/prices.xsl"));
        Object[][] questions = { { "9.95", 1L, "NL" }, { "9.95", 10L, "NL" }, { "31.40", 2L, "DE" }, { "24.00", 1L, "XX" } };
        for (Object[] q : questions) {
            String total;
            try {
                total = total(rules, (String) q[0], (Long) q[1], (String) q[2]);
            } catch (SaxonApiException e) {
                total = e.getMessage() + " (" + e.getErrorCode().getLocalName() + ")";
            }
            System.out.println(q[1] + " x " + q[0] + " to " + q[2] + ": " + total);
        }
    }
}
