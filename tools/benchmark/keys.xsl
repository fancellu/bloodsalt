<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:map="http://www.w3.org/2005/xpath-functions/map" xmlns:f="f" exclude-result-prefixes="#all">
  <xsl:key name="c" match="order" use="cust"/>
  <xsl:template match="/">
    <o>
      <xsl:for-each select="distinct-values(//cust)">
        <c n="{.}" t="{sum(key('c',.,$d)/qty)}"/>
      </xsl:for-each>
    </o>
  </xsl:template>
  <xsl:variable name="d" select="/"/>
</xsl:stylesheet>
