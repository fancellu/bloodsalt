<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:map="http://www.w3.org/2005/xpath-functions/map" xmlns:f="f" exclude-result-prefixes="#all">
  <xsl:template match="/">
    <o>
      <xsl:for-each select="//order[@region='r7']">
        <p><xsl:value-of select="path(.), generate-id(.) != ''"/></p>
      </xsl:for-each>
    </o>
  </xsl:template>
</xsl:stylesheet>
