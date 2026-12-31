import java.io.StringReader;
import java.io.StringWriter;
import java.util.List;
import javax.xml.transform.stream.StreamSource;
import net.sf.saxon.s9api.*;

/** What goes wrong while a stylesheet runs. The same as errors.blood, but the words are Saxon's. */
class Errors {
    static final String START = "<xsl:stylesheet version=\"3.0\" xmlns:xsl=\"http://www.w3.org/1999/XSL/Transform\" xmlns:my=\"urn:mine\">\n";
    static final String END = "\n</xsl:stylesheet>";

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
        StringBuilder out = new StringBuilder();
        try {
            Xslt30Transformer t = saxon.newXsltCompiler().compile(new StreamSource(new StringReader(START + body + END), "app:/my.xsl")).load30();
            t.setMessageHandler(m -> out.append(m.getStringValue()).append("\n"));
            // Saxon also tells standard error, unless there is somebody else to tell.
            t.setErrorReporter(e -> {});
            StringWriter text = new StringWriter();
            t.applyTemplates(saxon.newDocumentBuilder().build(new StreamSource(new StringReader("<books/>"))), t.newSerializer(text));
            out.append(text);
        } catch (SaxonApiException e) {
            out.append(show(e.getErrorCode(), e.getMessage(), e.getLineNumber()));
        }
        return out.toString();
    }

    public static void main(String[] args) {
        for (String body : List.of(FAILS, REFUSES)) System.out.println(attempt(body));
    }
}
