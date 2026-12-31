<?xml version="1.0" encoding="UTF-8"?>
<!-- JSON, or maps from a program, to TSV: a line for each thing to pack, express orders first. -->
<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
    exclude-result-prefixes="#all" expand-text="yes">

  <xsl:output method="text"/>
  <!-- An object is a map, an array is an array, null is nothing. -->
  <xsl:param name="orders" as="array(map(*))" select="json-doc('../data/orders.json')?orders"/>
  <xsl:variable name="books" select="doc('../data/books.xml')"/>
  <xsl:key name="book" match="book" use="@id"/>

  <xsl:template name="xsl:initial-template">
    <xsl:text>order&#9;customer&#9;copies&#9;title&#10;</xsl:text>
    <!-- `?*` takes the members out of an array. -->
    <xsl:for-each select="$orders?*">
      <xsl:sort select="?express" order="descending"/>
      <xsl:sort select="?id"/>
      <xsl:variable name="order" select="."/>
      <xsl:for-each select="?lines?*">
        <xsl:text>{$order?id}&#9;{$order?customer}&#9;{?copies}&#9;{key('book', ?book, $books)/title}&#10;</xsl:text>
      </xsl:for-each>
    </xsl:for-each>
  </xsl:template>

</xsl:stylesheet>
