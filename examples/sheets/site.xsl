<?xml version="1.0" encoding="UTF-8"?>
<!-- One document in, several files out: a page for each author, and an index of them. -->
<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" expand-text="yes">

  <xsl:output method="html" version="5"/>

  <xsl:template match="/">
    <html lang="en">
      <title>Authors</title>
      <xsl:for-each-group select="//book" group-by="author">
        <xsl:sort select="tokenize(current-grouping-key())[last()]"/>
        <xsl:variable name="page" select="'authors/' || lower-case(replace(current-grouping-key(), '\W+', '-')) || '.html'"/>
        <a href="{$page}">{current-grouping-key()}</a>
        <!-- `href` is relative to where the index goes. -->
        <xsl:result-document href="{$page}">
          <html lang="en">
            <title>{current-grouping-key()}</title>
            <xsl:for-each select="current-group()"><p>{title} ({year})</p></xsl:for-each>
          </html>
        </xsl:result-document>
      </xsl:for-each-group>
    </html>
  </xsl:template>

</xsl:stylesheet>
