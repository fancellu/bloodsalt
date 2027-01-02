<?xml version="1.0" encoding="UTF-8"?>
<!-- What `bloodsalt -saxon` has to do as Saxon does in a stylesheet: see saxon.xq. -->
<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:map="http://www.w3.org/2005/xpath-functions/map" exclude-result-prefixes="#all">
  <xsl:output indent="yes"/>

  <xsl:template name="xsl:initial-template">
    <all>
      <xsl:for-each select="'version', 'vendor', 'vendor-url', 'product-name', 'product-version', 'is-schema-aware', 'supports-streaming', 'xpath-version'">
        <property name="{.}"><xsl:value-of select="system-property('xsl:' || .)"/></property>
      </xsl:for-each>
      <zone><xsl:value-of select="implicit-timezone()"/></zone>

      <xsl:variable name="v" select="(0.1, 0.1e0, 0.1, xs:float(0.1), 1, 1e0, 9007199254740993, 9007199254740992e0, 9007199254740992, xs:double('NaN'), xs:float('NaN')),
        (xs:untypedAtomic('a'), 'a', xs:anyURI('a'), xs:dateTime('2020-01-01T00:00:00'), xs:dateTime('2020-01-01T00:00:00Z'), xs:date('2020-01-01'), xs:hexBinary('41'), xs:base64Binary('QQ=='),
        xs:dayTimeDuration('PT0S'), xs:yearMonthDuration('P0M'), true())"/>
      <by><xsl:for-each-group select="$v" group-by="."><xsl:value-of select="count(current-group()), ''"/></xsl:for-each-group></by>
      <adjacent><xsl:for-each-group select="$v" group-adjacent="."><xsl:value-of select="count(current-group()), ''"/></xsl:for-each-group></adjacent>
      <composite><xsl:for-each-group select="$v" group-by="., 1" composite="yes"><xsl:value-of select="count(current-group()), ''"/></xsl:for-each-group></composite>
      <distinct><xsl:value-of select="count(distinct-values($v))"/></distinct>

      <xsl:variable name="m" select="map { 1: 1, 2: 2, 3: 3, 4: 4, 5: 5 }"/>
      <back><xsl:value-of select="map:keys(map:put(map:remove($m, 2), 2, 0))"/></back>
      <all-back><xsl:value-of select="map:keys(fold-left((3, 1, 5, 4, 2), map:remove($m, 1 to 5), function($x, $i) { map:put($x, $i, 0) }))"/></all-back>
      <key><xsl:value-of select="map:keys(map:put($m, 1e0, 0)) ! (. instance of xs:double)"/></key>
    </all>
  </xsl:template>
</xsl:stylesheet>
