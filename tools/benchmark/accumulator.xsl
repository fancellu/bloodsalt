<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:map="http://www.w3.org/2005/xpath-functions/map" xmlns:f="f" exclude-result-prefixes="#all">
  <xsl:mode use-accumulators="q"/>
  <xsl:accumulator name="q" initial-value="0" as="xs:integer">
    <xsl:accumulator-rule match="qty" select="$value + xs:integer(.)"/>
  </xsl:accumulator>
  <xsl:template match="/">
    <o>
      <xsl:for-each select="orders/order">
        <q><xsl:value-of select="accumulator-after('q')"/></q>
      </xsl:for-each>
    </o>
  </xsl:template>
</xsl:stylesheet>
