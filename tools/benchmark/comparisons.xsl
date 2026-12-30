<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:map="http://www.w3.org/2005/xpath-functions/map" xmlns:f="f" exclude-result-prefixes="#all">
  <xsl:template match="/">
    <o>
      <xsl:for-each select="orders/order[position() mod 100 = 0]">
        <p><xsl:value-of select="count(preceding-sibling::order[qty = current()/qty])"/></p>
      </xsl:for-each>
    </o>
  </xsl:template>
</xsl:stylesheet>
