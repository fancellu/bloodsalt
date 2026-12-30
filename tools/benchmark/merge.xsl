<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:map="http://www.w3.org/2005/xpath-functions/map" xmlns:f="f" exclude-result-prefixes="#all">
  <xsl:template match="/">
    <o>
      <xsl:merge>
        <xsl:merge-source name="a" select="orders/order" sort-before-merge="yes">
          <xsl:merge-key select="xs:integer(substring(cust,2))"/>
        </xsl:merge-source>
        <xsl:merge-source name="b" select="1 to 8000">
          <xsl:merge-key select="."/>
        </xsl:merge-source>
        <xsl:merge-action>
          <m n="{count(current-merge-group())}"/>
        </xsl:merge-action>
      </xsl:merge>
    </o>
  </xsl:template>
</xsl:stylesheet>
