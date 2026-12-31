<?xml version="1.0" encoding="UTF-8"?>
<!-- The payments of an interest rate swap in FpML: a table in HTML, or in the mode `csv` lines for a spreadsheet.
     Knows periods of months and years, the last of which may be shorter, three day counts, and the holidays of the euro
     payment system. It does not know short first periods, compounding, or amounts that change. -->
<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
    xmlns:map="http://www.w3.org/2005/xpath-functions/map" xmlns:f="urn:example:swap"
    xpath-default-namespace="http://www.fpml.org/FpML-5/confirmation" expand-text="yes" exclude-result-prefixes="#all">

  <xsl:output method="html" version="5" indent="yes"/>
  <xsl:mode name="csv" on-no-match="shallow-skip"/>
  <!-- `href="castle"` leads to `id="castle"`. -->
  <xsl:key name="id" match="*[@id]" use="@id"/>

  <!-- ==== What comes out ==== -->

  <xsl:template match="/">
    <html lang="en">
      <head><title>Swap {//tradeId[1]}</title></head>
      <body>
        <h1>Swap {//tradeId[1]}, traded on {format-date(//tradeDate, '[D] [MNn] [Y]')}</h1>
        <xsl:apply-templates select="//swapStream"/>
      </body>
    </html>
  </xsl:template>

  <xsl:template match="swapStream">
    <h2>{f:party(payerPartyReference)} pays {f:rate(.)} on {.//currency} {format-number(.//notionalStepSchedule/initialValue, '#,##0')}</h2>
    <table>
      <tr><th>From</th><th>To</th><th>Days</th><th>Rate set on</th><th>Paid</th></tr>
      <xsl:for-each select="f:periods(.)">
        <tr><td>{?from}</td><td>{?to}</td><td>{?days}</td><td>{?fixing}</td><td>{?amount ! format-number(., '#,##0.00')}</td></tr>
      </xsl:for-each>
    </table>
  </xsl:template>

  <xsl:template match="/" mode="csv">
    <xsl:result-document method="text">
      <xsl:text>payer,from,to,days,fixing,currency,amount&#10;</xsl:text>
      <xsl:apply-templates select="//swapStream" mode="csv"/>
    </xsl:result-document>
  </xsl:template>

  <xsl:template match="swapStream" mode="csv">
    <xsl:variable name="leg" select="."/>
    <xsl:for-each select="f:periods(.)">
      <xsl:value-of select="f:quoted(f:party($leg/payerPartyReference)), ?from, ?to, ?days, string(?fixing), $leg//currency, string(?amount)" separator=","/>
      <xsl:text>&#10;</xsl:text>
    </xsl:for-each>
  </xsl:template>

  <!-- A name can have a comma in it. -->
  <xsl:function name="f:quoted" as="xs:string">
    <xsl:param name="s" as="xs:string"/>
    <xsl:sequence select="if (matches($s, '[,&quot;\r\n]')) then '&quot;' || replace($s, '&quot;', '&quot;&quot;') || '&quot;' else $s"/>
  </xsl:function>

  <!-- ==== What the trade says ==== -->

  <xsl:function name="f:party" as="xs:string">
    <xsl:param name="ref" as="element()"/>
    <xsl:sequence select="key('id', $ref/@href, root($ref))/partyName/string()"/>
  </xsl:function>

  <xsl:function name="f:rate" as="xs:string">
    <xsl:param name="leg" as="element(swapStream)"/>
    <xsl:variable name="fixed" select="$leg//fixedRateSchedule/initialValue"/>
    <xsl:variable name="spread" select="$leg//spreadSchedule/initialValue"/>
    <xsl:sequence select="
        if ($fixed) then format-number($fixed, '0.00#%')
        else $leg//floatingRateIndex || $spread ! (' + ' || format-number(., '0.00#%'))"/>
  </xsl:function>

  <!-- The periods of a leg, each a map. A floating leg has no amounts yet, as nobody knows the rate. -->
  <xsl:function name="f:periods" as="map(*)*">
    <xsl:param name="leg" as="element(swapStream)"/>
    <xsl:variable name="dates" select="$leg/calculationPeriodDates"/>
    <xsl:variable name="every" select="$dates/calculationPeriodFrequency"/>
    <xsl:variable name="step" select="xs:yearMonthDuration('P' || $every/periodMultiplier || $every/period)"/>
    <xsl:variable name="notional" select="xs:decimal($leg//notionalStepSchedule/initialValue)"/>
    <xsl:variable name="fixed" select="$leg//fixedRateSchedule/initialValue ! xs:decimal(.)"/>
    <xsl:variable name="lag" select="$leg/resetDates/fixingDates/periodMultiplier ! xs:integer(.)"/>
    <xsl:variable name="start" select="xs:date($dates/effectiveDate/unadjustedDate)"/>
    <xsl:variable name="end" select="xs:date($dates/terminationDate/unadjustedDate)"/>
    <!-- Where one period ends and the next one starts. Each counts from the start, so that a short month does not pull all
         later ones forward. The first and the last date have rules of their own for holidays. -->
    <xsl:variable name="bounds" as="xs:date*" select="
        f:adjusted($start, $dates/effectiveDate/dateAdjustments),
        ((1 to 1200) ! ($start + . * $step))[. lt $end] ! f:adjusted(., $dates/calculationPeriodDatesAdjustments),
        f:adjusted($end, $dates/terminationDate/dateAdjustments)"/>
    <xsl:for-each select="1 to count($bounds) - 1">
      <xsl:variable name="from" select="$bounds[current()]"/>
      <xsl:variable name="to" select="$bounds[current() + 1]"/>
      <xsl:sequence select="map {
          'from': $from,
          'to': $to,
          'days': days-from-duration($to - $from),
          'fixing': $lag ! f:days-before($from, -.),
          'amount': $fixed ! round($notional * . * f:year-fraction($from, $to, $leg//dayCountFraction), 2)
      }"/>
    </xsl:for-each>
  </xsl:function>

  <!-- ==== Dates ==== -->

  <xsl:function name="f:year-fraction" as="xs:decimal">
    <xsl:param name="from" as="xs:date"/>
    <xsl:param name="to" as="xs:date"/>
    <xsl:param name="basis" as="xs:string"/>
    <xsl:variable name="days" select="days-from-duration($to - $from)"/>
    <xsl:choose>
      <xsl:when test="$basis = 'ACT/360'"><xsl:sequence select="$days div 360"/></xsl:when>
      <xsl:when test="$basis = 'ACT/365.FIXED'"><xsl:sequence select="$days div 365"/></xsl:when>
      <xsl:when test="$basis = '30E/360'">
        <xsl:sequence select="(360 * (year-from-date($to) - year-from-date($from)) + 30 * (month-from-date($to) - month-from-date($from))
            + min((day-from-date($to), 30)) - min((day-from-date($from), 30))) div 360"/>
      </xsl:when>
      <xsl:otherwise><xsl:sequence select="error(xs:QName('f:basis'), 'I do not know the day count ' || $basis)"/></xsl:otherwise>
    </xsl:choose>
  </xsl:function>

  <!-- A date that is not a working day moves, the way the trade says. -->
  <xsl:function name="f:adjusted" as="xs:date">
    <xsl:param name="d" as="xs:date"/>
    <xsl:param name="rule" as="element()"/>
    <xsl:variable name="next" select="((0 to 9) ! ($d + . * xs:dayTimeDuration('P1D')))[f:is-open(.)][1]"/>
    <xsl:variable name="last" select="((0 to 9) ! ($d - . * xs:dayTimeDuration('P1D')))[f:is-open(.)][1]"/>
    <xsl:choose>
      <xsl:when test="$rule/businessDayConvention = 'NONE'"><xsl:sequence select="$d"/></xsl:when>
      <xsl:when test="$rule/businessDayConvention = 'FOLLOWING'"><xsl:sequence select="$next"/></xsl:when>
      <xsl:when test="$rule/businessDayConvention = 'PRECEDING'"><xsl:sequence select="$last"/></xsl:when>
      <!-- The next one, unless that is in another month. -->
      <xsl:when test="$rule/businessDayConvention = 'MODFOLLOWING'">
        <xsl:sequence select="if (month-from-date($next) = month-from-date($d)) then $next else $last"/>
      </xsl:when>
      <xsl:otherwise><xsl:sequence select="error(xs:QName('f:convention'), 'I do not know the convention ' || $rule/businessDayConvention)"/></xsl:otherwise>
    </xsl:choose>
  </xsl:function>

  <!-- So many working days before a date. None is the date itself. -->
  <xsl:function name="f:days-before" as="xs:date">
    <xsl:param name="d" as="xs:date"/>
    <xsl:param name="n" as="xs:integer"/>
    <xsl:sequence select="if ($n = 0) then $d else ((1 to 9 + 2 * $n) ! ($d - . * xs:dayTimeDuration('P1D')))[f:is-open(.)][$n]"/>
  </xsl:function>

  <xsl:function name="f:is-open" as="xs:boolean" cache="yes">
    <xsl:param name="d" as="xs:date"/>
    <xsl:variable name="easter" select="f:easter(year-from-date($d))"/>
    <xsl:sequence select="not(format-date($d, '[F1]') = ('6', '7')
        or format-date($d, '[M01]-[D01]') = ('01-01', '05-01', '12-25', '12-26')
        or $d = ($easter - xs:dayTimeDuration('P2D'), $easter + xs:dayTimeDuration('P1D')))"/>
  </xsl:function>

  <!-- The method of Meeus, Jones and Butcher. -->
  <xsl:function name="f:easter" as="xs:date" cache="yes">
    <xsl:param name="y" as="xs:integer"/>
    <xsl:sequence select="
        let $a := $y mod 19, $b := $y idiv 100, $c := $y mod 100,
            $g := (8 * $b + 13) idiv 25,
            $h := (19 * $a + $b - $b idiv 4 - $g + 15) mod 30,
            $l := (32 + 2 * ($b mod 4) + 2 * ($c idiv 4) - $h - $c mod 4) mod 7,
            $m := ($a + 11 * $h + 22 * $l) idiv 451,
            $n := $h + $l - 7 * $m + 114
        return xs:date($y || '-' || format-integer($n idiv 31, '00') || '-' || format-integer($n mod 31 + 1, '00'))"/>
  </xsl:function>

</xsl:stylesheet>
