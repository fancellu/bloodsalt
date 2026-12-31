<?xml version="1.0" encoding="UTF-8"?>
<!-- Only functions: rules that change more often than the program that asks for them. -->
<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
    xmlns:p="urn:example:prices" exclude-result-prefixes="#all">

  <!-- `visibility="public"`, or nobody outside can call it. -->
  <xsl:function name="p:total" as="xs:decimal" visibility="public">
    <xsl:param name="price" as="xs:decimal"/>
    <xsl:param name="copies" as="xs:integer"/>
    <xsl:param name="country" as="xs:string"/>
    <xsl:sequence select="round($price * $copies * (1 - p:discount($copies)) * (1 + p:vat($country)), 2)"/>
  </xsl:function>

  <xsl:function name="p:discount" as="xs:decimal">
    <xsl:param name="copies" as="xs:integer"/>
    <xsl:sequence select="if ($copies ge 10) then 0.1 else 0"/>
  </xsl:function>

  <!-- The VAT on books. -->
  <xsl:function name="p:vat" as="xs:decimal">
    <xsl:param name="country" as="xs:string"/>
    <xsl:variable name="rates" select="map { 'DE': 0.07, 'NL': 0.09, 'IE': 0 }"/>
    <xsl:sequence select="($rates($country), error(xs:QName('p:country'), 'We do not sell to ' || $country))[1]"/>
  </xsl:function>

</xsl:stylesheet>
