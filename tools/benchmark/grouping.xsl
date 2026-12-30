<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:map="http://www.w3.org/2005/xpath-functions/map" xmlns:f="f" exclude-result-prefixes="#all">
  <xsl:template match="/">
    <o>
      <xsl:for-each-group select="orders/order" group-by="@region">
        <xsl:sort select="current-grouping-key()"/>
        <g k="{current-grouping-key()}" n="{count(current-group())}" s="{format-number(sum(current-group()/(qty*price)),'#,##0.00')}"/>
      </xsl:for-each-group>
    </o>
  </xsl:template>
</xsl:stylesheet>
