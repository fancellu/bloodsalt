import java.io.StringReader;
import java.io.StringWriter;
import javax.xml.transform.stream.StreamSource;
import net.sf.saxon.s9api.*;

/** A text in, a text out. The same as hello.blood. */
class Hello {
    static final String BOOKS = """
        <books>
          <book><title>Dracula</title><year>1897</year></book>
          <book><title>Carmilla</title><year>1872</year></book>
        </books>
        """;

    static final String SHEET = """
        <xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" expand-text="yes">
          <xsl:output method="html" indent="yes"/>
          <xsl:template match="/books">
            <ul>
              <xsl:for-each select="book">
                <xsl:sort select="year"/>
                <li>{title} ({year})</li>
              </xsl:for-each>
            </ul>
          </xsl:template>
        </xsl:stylesheet>
        """;

    // Applies a stylesheet to a document.
    static String transform(String sheet, String source) throws SaxonApiException {
        Processor saxon = new Processor(false);
        XsltExecutable compiled = saxon.newXsltCompiler().compile(new StreamSource(new StringReader(sheet)));
        XdmNode doc = saxon.newDocumentBuilder().build(new StreamSource(new StringReader(source)));
        Xslt30Transformer t = compiled.load30();
        StringWriter out = new StringWriter();
        t.applyTemplates(doc, t.newSerializer(out));
        return out.toString();
    }

    public static void main(String[] args) throws SaxonApiException {
        System.out.print(transform(SHEET, BOOKS));
    }
}
