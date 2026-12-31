<?xml version="1.0" encoding="UTF-8"?>
<!-- XML to HTML: the books in groups, the oldest first. -->
<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
    expand-text="yes" exclude-result-prefixes="#all">

  <xsl:output method="html" version="5" indent="yes"/>
  <xsl:param name="title" as="xs:string" select="'Books'"/>
  <!-- Only these genres. All of them, when nobody says which. -->
  <xsl:param name="genres" as="xs:string*" select="distinct-values(//@genre)"/>

  <xsl:template match="/books">
    <html lang="en">
      <head><title>{$title}</title></head>
      <body>
        <h1>{$title}</h1>
        <xsl:for-each-group select="book[@genre = $genres]" group-by="@genre">
          <xsl:sort select="current-grouping-key()"/>
          <h2>{current-grouping-key()} ({count(current-group())})</h2>
          <ul>
            <xsl:apply-templates select="current-group()">
              <xsl:sort select="xs:integer(year)"/>
            </xsl:apply-templates>
          </ul>
        </xsl:for-each-group>
      </body>
    </html>
  </xsl:template>

  <xsl:template match="book">
    <li><i>{title}</i> by {string-join(author, ' and ')}, {year}</li>
  </xsl:template>

</xsl:stylesheet>
