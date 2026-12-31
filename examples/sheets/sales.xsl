<?xml version="1.0" encoding="UTF-8"?>
<!-- CSV to JSON: what was sold of each book. There is no source document: the stylesheet reads both files itself. -->
<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
    xmlns:map="http://www.w3.org/2005/xpath-functions/map" xmlns:array="http://www.w3.org/2005/xpath-functions/array"
    xmlns:f="urn:example:csv" exclude-result-prefixes="#all">

  <xsl:output method="json" indent="yes"/>
  <!-- Both are relative to the stylesheet. -->
  <xsl:param name="csv" as="xs:string" select="'../data/sales.csv'"/>
  <xsl:param name="books" as="document-node()" select="doc('../data/books.xml')"/>
  <xsl:key name="book" match="book" use="@id"/>

  <xsl:template name="xsl:initial-template">
    <xsl:variable name="sales" select="f:records(unparsed-text-lines(resolve-uri($csv, static-base-uri())))"/>
    <xsl:map>
      <xsl:map-entry key="'from'" select="min($sales?date ! xs:date(.)) ! string()"/>
      <xsl:map-entry key="'copies'" select="sum($sales?copies ! xs:integer(.))"/>
      <xsl:map-entry key="'books'">
        <xsl:variable name="rows" as="map(*)*">
          <xsl:for-each-group select="$sales" group-by="?book">
            <xsl:variable name="book" select="key('book', current-grouping-key(), $books)"/>
            <xsl:variable name="copies" select="sum(current-group()?copies ! xs:integer(.))"/>
            <xsl:sequence select="map {
                'title': string($book/title),
                'copies': $copies,
                'revenue': $copies * xs:decimal($book/price),
                'customers': array { distinct-values(current-group()?customer) }
            }"/>
          </xsl:for-each-group>
        </xsl:variable>
        <xsl:sequence select="array { sort($rows, (), function($r) { -$r?copies }) }"/>
      </xsl:map-entry>
    </xsl:map>
  </xsl:template>

  <!-- A map for each line, with the names from the first line as its keys. -->
  <xsl:function name="f:records" as="map(*)*">
    <xsl:param name="lines" as="xs:string*"/>
    <xsl:variable name="names" select="$lines[1] ! f:fields(.)"/>
    <xsl:for-each select="tail($lines)[normalize-space()]">
      <xsl:variable name="fields" select="f:fields(.)"/>
      <xsl:sequence select="map:merge(for $i in 1 to count($names) return map { $names[$i]: $fields[$i] })"/>
    </xsl:for-each>
  </xsl:function>

  <!-- The fields of a line. `tokenize(., ',')` would cut "Harker, Jonathan" in two. A quote inside quotes is doubled.
       What this cannot do is a line break inside quotes. -->
  <xsl:function name="f:fields" as="xs:string*">
    <xsl:param name="line" as="xs:string"/>
    <xsl:analyze-string select="',' || $line" regex=',(?:"((?:[^"]|"")*)"|([^,]*))'>
      <xsl:matching-substring>
        <xsl:sequence select="replace(regex-group(1), '&quot;&quot;', '&quot;') || regex-group(2)"/>
      </xsl:matching-substring>
      <xsl:non-matching-substring>
        <xsl:sequence select="error(xs:QName('f:line'), 'This is not CSV: ' || $line)"/>
      </xsl:non-matching-substring>
    </xsl:analyze-string>
  </xsl:function>

</xsl:stylesheet>
