<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:map="http://www.w3.org/2005/xpath-functions/map" xmlns:f="f" exclude-result-prefixes="#all">
  <xsl:template match="/">
    <o>
      <xsl:iterate select="//order">
        <xsl:param name="t" select="0" as="xs:decimal"/>
        <xsl:param name="m" select="map{}" as="map(*)"/>
        <xsl:on-completion>
          <t><xsl:value-of select="$t, map:size($m)"/></t>
        </xsl:on-completion>
        <xsl:next-iteration>
          <xsl:with-param name="t" select="$t + xs:decimal(price)"/>
          <xsl:with-param name="m" select="map:put($m, string(cust), .)"/>
        </xsl:next-iteration>
      </xsl:iterate>
    </o>
  </xsl:template>
</xsl:stylesheet>
