import java.io.StringReader;
import java.io.StringWriter;
import java.util.ArrayList;
import java.util.List;
import javax.xml.transform.stream.StreamSource;
import net.sf.saxon.s9api.*;

/** What goes wrong, and how to tell people. The same as errors.blood, but the words are Saxon's. */
class Errors {
    static final String START = "<xsl:stylesheet version=\"3.0\" xmlns:xsl=\"http://www.w3.org/1999/XSL/Transform\" xmlns:my=\"urn:mine\">\n";
    static final String END = "\n</xsl:stylesheet>";

    static final String WRONG = """
        <xsl:template match="/">
          <xsl:value-of select="1 +"/>
          <xsl:value-of select="$nobody"/>
        </xsl:template>
        """;

    static final String FAILS = """
        <xsl:template match="/">
          <xsl:message>I am going to divide</xsl:message>
          <xsl:value-of select="1 div 0"/>
        </xsl:template>
        """;

    static final String REFUSES = """
        <xsl:template match="/">
          <xsl:sequence select="error(QName('urn:mine', 'my:empty'), 'There are no books in it')"/>
        </xsl:template>
        """;

    // An error in one line.
    static String show(QName code, String text, int line) {
        String name = code == null ? "" : code.getNamespaceUri().toString().endsWith("xqt-errors") ? code.getLocalName() : code.getEQName();
        return name + ": " + text + " (line " + line + ")\n";
    }

    // The result of a stylesheet, or what is wrong with it.
    static String attempt(String body) {
        Processor saxon = new Processor(false);
        XsltCompiler compiler = saxon.newXsltCompiler();
        // Without a list, they go to standard error.
        List<XmlProcessingError> reported = new ArrayList<>();
        compiler.setErrorList(reported);
        StringBuilder out = new StringBuilder();
        XsltExecutable compiled;
        try {
            compiled = compiler.compile(new StreamSource(new StringReader(START + body + END), "app:/my.xsl"));
        } catch (SaxonApiException e) {
            for (XmlProcessingError r : reported) if (!r.isWarning()) out.append(show(r.getErrorCode(), r.getMessage(), r.getLocation().getLineNumber()));
            return out.toString();
        }
        try {
            XdmNode doc = saxon.newDocumentBuilder().build(new StreamSource(new StringReader("<books/>")));
            Xslt30Transformer t = compiled.load30();
            t.setMessageHandler(m -> out.append("message: ").append(m.getStringValue()).append("\n"));
            // Saxon also tells standard error, unless there is somebody else to tell.
            t.setErrorReporter(e -> {});
            StringWriter text = new StringWriter();
            t.applyTemplates(doc, t.newSerializer(text));
            out.append(text);
        } catch (SaxonApiException e) {
            out.append(show(e.getErrorCode(), e.getMessage(), e.getLineNumber()));
        }
        return out.toString();
    }

    public static void main(String[] args) {
        for (String body : List.of(WRONG, FAILS, REFUSES)) System.out.println(attempt(body));
    }
}
