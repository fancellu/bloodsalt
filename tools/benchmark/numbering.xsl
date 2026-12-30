<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:map="http://www.w3.org/2005/xpath-functions/map" xmlns:f="f" exclude-result-prefixes="#all">
  <xsl:template match="order">
    <xsl:if test="position() mod 20 = 0">
      <x>
        <xsl:number/>
        |
        <xsl:number level="any"/>
      </x>
    </xsl:if>
  </xsl:template>
  <xsl:template match="/orders">
    <o>
      <xsl:apply-templates select="order[position() le 20000]"/>
    </o>
  </xsl:template>
</xsl:stylesheet>
