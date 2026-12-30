<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:map="http://www.w3.org/2005/xpath-functions/map" xmlns:f="f" exclude-result-prefixes="#all">
  <xsl:template match="/">
    <o>
      <xsl:for-each select="//note">
        <xsl:analyze-string select="." regex="[0-9]+">
          <xsl:matching-substring>
            <b><xsl:value-of select="."/></b>
          </xsl:matching-substring>
          <xsl:non-matching-substring>
            <xsl:value-of select="upper-case(.)"/>
          </xsl:non-matching-substring>
        </xsl:analyze-string>
      </xsl:for-each>
    </o>
  </xsl:template>
</xsl:stylesheet>
