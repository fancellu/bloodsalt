<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
                xmlns:array="http://www.w3.org/2005/xpath-functions/array" xmlns:f="urn:cellar" xmlns="http://www.w3.org/1999/xhtml" expand-text="yes" exclude-result-prefixes="#all">

  <!-- All pages of the cellar. The server starts with a named template, shelf, jar, pulse or trouble, and $page is what the page is about: a map, made of a
       struct in site.blood. Text goes into the page through {...}, which escapes it. So whatever somebody types stays text. -->

  <xsl:output method="html" html-version="5" encoding="UTF-8" indent="no"/>
  <xsl:param name="page" as="map(*)"/>

  <xsl:variable name="jar" select="1000"/>
  <xsl:variable name="low" select="100"/>
  <xsl:variable name="grains" select="map { 'fine': 'Fine', 'coarse': 'Coarse', 'flake': 'Flake', 'rock': 'Rock' }"/>
  <xsl:variable name="said" select="map { 'added': 'It is on the shelf.', 'changed': 'Changed.', 'taken': 'Taken.', 'removed': 'Thrown out.' }"/>

  <!-- ==== The frame of every page ==== -->

  <xsl:template name="frame">
    <xsl:param name="title" as="xs:string"/>
    <xsl:param name="here" as="xs:string" select="''"/>
    <xsl:param name="again" as="xs:integer?"/>
    <xsl:param name="body" as="node()*"/>
    <html lang="en">
      <head>
        <title>{$title} - Cellar</title>
        <meta name="viewport" content="width=device-width, initial-scale=1"/>
        <xsl:if test="$again"><meta http-equiv="refresh" content="{$again}"/></xsl:if>
        <link rel="stylesheet" href="/look/cellar.css"/>
      </head>
      <body>
        <header>
          <a class="wordmark" href="/">Cellar</a>
          <nav aria-label="Pages">
            <xsl:for-each select="['/', 'Shelf'], ['/salts/new', 'Add a salt'], ['/pulse', 'Pulse']">
              <a href="{.(1)}">
                <xsl:if test=".(1) = $here"><xsl:attribute name="aria-current" select="'page'"/></xsl:if>
                <xsl:value-of select=".(2)"/>
              </a>
            </xsl:for-each>
          </nav>
        </header>
        <main><xsl:sequence select="$body"/></main>
      </body>
    </html>
  </xsl:template>

  <xsl:template name="said">
    <xsl:if test="$said($page?done)"><p class="said" role="status">{$said($page?done)}</p></xsl:if>
  </xsl:template>

  <!-- ==== The shelf ==== -->

  <xsl:template name="shelf">
    <xsl:variable name="q" select="lower-case(normalize-space($page?q))"/>
    <xsl:variable name="found" as="map(*)*" select="$page?salts?*[$page?grain = ('', ?grain)][contains(lower-case(string-join((?name, ?origin, ?note), ' ')), $q)]"/>
    <xsl:call-template name="frame">
      <xsl:with-param name="title" select="'Shelf'"/>
      <xsl:with-param name="here" select="'/'"/>
      <xsl:with-param name="body">
        <xsl:call-template name="said"/>
        <form class="find" action="/" role="search">
          <label>Find <input type="search" name="q" value="{$page?q}" placeholder="name, origin or note" maxlength="60"/></label>
          <label>Grain
            <select name="grain">
              <option value="">any</option>
              <xsl:for-each select="'fine', 'coarse', 'flake', 'rock'">
                <option value="{.}"><xsl:if test=". = $page?grain"><xsl:attribute name="selected"/></xsl:if>{$grains(.)}</option>
              </xsl:for-each>
            </select>
          </label>
          <label>First
            <select name="sort">
              <xsl:for-each select="['', 'by name'], ['least', 'the emptiest'], ['new', 'the newest']">
                <option value="{.(1)}"><xsl:if test=".(1) = $page?sort"><xsl:attribute name="selected"/></xsl:if>{.(2)}</option>
              </xsl:for-each>
            </select>
          </label>
          <button>Show</button>
        </form>
        <script src="/look/cellar.js"/>

        <xsl:choose>
          <xsl:when test="empty($page?salts?*)">
            <div class="nothing">
              <h1>The shelves are empty</h1>
              <p>Every jar gets a name, where it is from, and how much is in it. The shelf shows at a glance what is running low.</p>
              <p><a class="button" href="/salts/new">Add the first salt</a></p>
            </div>
          </xsl:when>
          <xsl:when test="empty($found)">
            <div class="nothing">
              <h1>No salt like that</h1>
              <p>None of the {array:size($page?salts)} jars fits. <a href="/">Show all of them</a></p>
            </div>
          </xsl:when>
          <xsl:otherwise>
            <h1 class="count">
              <xsl:value-of select="count($found)"/>
              <xsl:value-of select="if (count($found) = 1) then ' jar, ' else ' jars, '"/>
              <xsl:value-of select="format-number(sum($found?grams) div 1000, '0.00')"/> kg
              <xsl:variable name="less" select="count($found[?grams lt $low])"/>
              <xsl:if test="$less"><span class="low">{$less} running low</span></xsl:if>
            </h1>
            <ul class="shelf">
              <xsl:for-each select="$found">
                <xsl:sort select="if ($page?sort = 'least') then ?grams else if ($page?sort = 'new') then -?id else 0"/>
                <xsl:sort select="lower-case(?name)"/>
                <li>
                  <a href="/salts/{?id}">
                    <xsl:call-template name="jar-drawing"><xsl:with-param name="salt" select="."/></xsl:call-template>
                    <span class="board"/>
                    <span class="name">{?name}</span>
                    <span class="origin">{?origin}</span>
                    <span class="amount">
                      <xsl:text>{$grains(?grain)}, </xsl:text>
                      <span><xsl:if test="?grams lt $low"><xsl:attribute name="class" select="'low'"/></xsl:if>{?grams} g</span>
                    </span>
                  </a>
                </li>
              </xsl:for-each>
            </ul>
          </xsl:otherwise>
        </xsl:choose>
      </xsl:with-param>
    </xsl:call-template>
  </xsl:template>

  <!-- ==== One jar: to look at, to change, and to add ==== -->

  <xsl:template name="jar">
    <xsl:variable name="now" select="$page?now" as="map(*)?"/>
    <xsl:variable name="form" select="$page?filled" as="map(*)"/>
    <xsl:variable name="title" select="if (exists($now)) then $now?name else 'Add a salt'"/>
    <xsl:call-template name="frame">
      <xsl:with-param name="title" select="$title"/>
      <xsl:with-param name="here" select="if (exists($now)) then '' else '/salts/new'"/>
      <xsl:with-param name="body">
        <xsl:call-template name="said"/>
        <div class="one">
          <div class="side">
            <!-- For a new one, the jar shows what the form says. -->
            <xsl:call-template name="jar-drawing">
              <xsl:with-param name="salt" select="($now, map { 'id': 0, 'name': 'An empty jar', 'grain': 'coarse', 'colour': '#ece7dc', 'grams': 0 })[1]"/>
            </xsl:call-template>
            <span class="board"/>
            <xsl:if test="exists($now)">
              <p class="left"><b>{$now?grams} g</b> left<xsl:if test="$now?grams lt $low"><xsl:text>, </xsl:text><span class="low">running low</span></xsl:if></p>
              <xsl:if test="$now?grams gt 0">
                <form method="post" action="/salts/{$page?id}/take" class="take">
                  <label for="take">Take some out</label>
                  <span class="row"><input id="take" name="grams" type="number" min="1" max="{$now?grams}" value="{min((20, $now?grams))}" required=""/> g <button>Take</button></span>
                  <xsl:sequence select="f:problem('take')"/>
                </form>
              </xsl:if>
            </xsl:if>
          </div>
          <div class="form">
            <h1>{$title}</h1>
            <form method="post" action="{if (exists($now)) then '/salts/' || $page?id else '/salts'}">
              <xsl:sequence select="f:field('name', 'Name', $form?name), f:field('origin', 'Where it is from', $form?origin)"/>
              <fieldset>
                <legend>Grain</legend>
                <xsl:for-each select="'fine', 'coarse', 'flake', 'rock'">
                  <label class="grain">
                    <input type="radio" name="grain" value="{.}"><xsl:if test=". = $form?grain"><xsl:attribute name="checked"/></xsl:if></input>
                    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 34" aria-hidden="true">
                      <defs><xsl:sequence select="f:pattern('g-' || ., ., 'currentColor')"/></defs>
                      <rect width="64" height="34" fill="url(#g-{.})"/>
                    </svg>
                    <span>{$grains(.)}</span>
                  </label>
                </xsl:for-each>
                <xsl:sequence select="f:problem('grain')"/>
              </fieldset>
              <div class="pair">
                <p><label for="colour">Colour</label><input type="color" id="colour" name="colour" value="{$form?colour}"/><xsl:sequence select="f:problem('colour')"/></p>
                <p><label for="grams">Grams in the jar</label><input type="number" id="grams" name="grams" min="0" max="{$jar}" value="{$form?grams}" required=""/><xsl:sequence select="f:problem('grams')"/></p>
              </div>
              <p><label for="note">Note</label><textarea id="note" name="note" rows="3" maxlength="500">{$form?note}</textarea><xsl:sequence select="f:problem('note')"/></p>
              <p class="row"><button class="main">{if (exists($now)) then 'Save changes' else 'Put it on the shelf'}</button> <a href="/">Back to the shelf</a></p>
            </form>
            <xsl:if test="exists($now)">
              <details>
                <summary>Throw it out</summary>
                <form method="post" action="/salts/{$page?id}/remove"><p>The jar and its note are gone for good.</p><button class="gone">Throw out {$now?name}</button></form>
              </details>
            </xsl:if>
          </div>
        </div>
      </xsl:with-param>
    </xsl:call-template>
  </xsl:template>

  <xsl:function name="f:field" as="element()">
    <xsl:param name="name"/>
    <xsl:param name="label"/>
    <xsl:param name="value"/>
    <p>
      <label for="{$name}">{$label}</label>
      <input id="{$name}" name="{$name}" value="{$value}" maxlength="60" required="" autocomplete="off">
        <xsl:if test="$page?problems?*?field = $name"><xsl:attribute name="aria-invalid" select="'true'"/><xsl:attribute name="aria-describedby" select="$name || '-problem'"/></xsl:if>
      </input>
      <xsl:sequence select="f:problem($name)"/>
    </p>
  </xsl:function>

  <!-- What is wrong with a field, if anything. -->
  <xsl:function name="f:problem" as="element()?">
    <xsl:param name="field"/>
    <xsl:for-each select="$page?problems?*[?field = $field][1]"><span class="problem" id="{$field}-problem">{?text}</span></xsl:for-each>
  </xsl:function>

  <!-- ==== Drawings ==== -->

  <!-- A jar with as much in it as there is. The inside goes from y = 40 to y = 172. -->
  <xsl:template name="jar-drawing">
    <xsl:param name="salt" as="map(*)"/>
    <xsl:variable name="id" select="$salt?id"/>
    <xsl:variable name="top" select="172 - round(128 * min(($salt?grams, $jar)) div $jar)"/>
    <svg xmlns="http://www.w3.org/2000/svg" class="jar" viewBox="0 16 120 157" role="img" aria-label="{$salt?name}: {$salt?grams} g, {lower-case($grains($salt?grain))}" style="view-transition-name: jar-{$id}">
      <defs>
        <xsl:sequence select="f:pattern('p' || $id, $salt?grain, $salt?colour)"/>
        <clipPath id="c{$id}"><path d="M14 52 Q14 38 28 38 H92 Q106 38 106 52 V160 Q106 172 94 172 H26 Q14 172 14 160 Z"/></clipPath>
      </defs>
      <path class="glass" d="M14 52 Q14 38 28 38 H92 Q106 38 106 52 V160 Q106 172 94 172 H26 Q14 172 14 160 Z"/>
      <xsl:if test="$salt?grams gt 0">
        <g clip-path="url(#c{$id})">
          <!-- Salt is never level: it lies as it was poured. -->
          <xsl:variable name="heap" select="'M10 ' || $top + 4 || ' Q34 ' || $top - 5 || ' 60 ' || $top || ' T110 ' || $top + 2 || ' V176 H10 Z'"/>
          <path d="{$heap}" fill="{$salt?colour}" fill-opacity="0.3"/>
          <path d="{$heap}" fill="url(#p{$id})"/>
        </g>
      </xsl:if>
      <path class="rim" d="M14 52 Q14 38 28 38 H92 Q106 38 106 52 V160 Q106 172 94 172 H26 Q14 172 14 160 Z"/>
      <path class="lid" d="M23 18 H97 V38 H23 Z"/>
      <path class="ribs" d="M33 18 V38 M42 18 V38 M51 18 V38 M60 18 V38 M69 18 V38 M78 18 V38 M87 18 V38"/>
    </svg>
  </xsl:template>

  <!-- What a grain looks like from near by. -->
  <xsl:function name="f:pattern" as="element()">
    <xsl:param name="id"/>
    <xsl:param name="grain"/>
    <xsl:param name="colour"/>
    <xsl:variable name="shapes" select="map {
      'fine':   [5, 'M1 1h1v1h-1z M3.4 2.2h1v1h-1z M1.8 3.8h1v1h-1z'],
      'coarse': [12, 'M1 2l3 -1 2 2 -1 3 -3 0z M8 1l3 1 0 3 -3 0z M6.500 7l3 0 1 3 -3 1 -2 -2z M1 8l2 -1 1 2 -1 2 -2 0z'],
      'flake':  [16, 'M1 5l7 -4 1 2 -7 4z M10 8l5 -5 1 1.500 -5 5z M2 13l6 -4 1.500 1.500 -6 4.500z M10 15l3 -4 2 0.500 -2 4z'],
      'rock':   [30, 'M2 4l8 -3 6 4 -2 8 -8 2 -5 -5z M19 3l7 -1 3 6 -4 6 -7 -3z M4 19l7 -2 5 5 -3 6 -8 -1z M18 17l8 -1 3 7 -6 6 -6 -4z']
    }"/>
    <xsl:variable name="shape" select="$shapes($grain)"/>
    <pattern xmlns="http://www.w3.org/2000/svg" id="{$id}" width="{$shape(1)}" height="{$shape(1)}" patternUnits="userSpaceOnUse"><path d="{$shape(2)}" fill="{$colour}"/></pattern>
  </xsl:function>

  <!-- ==== How the server is doing ==== -->

  <xsl:template name="pulse">
    <xsl:variable name="readings" select="$page?history?*, $page?now" as="map(*)+"/>
    <xsl:variable name="settled" select="$page?settled" as="map(*)?"/>
    <xsl:variable name="pages" select="$page?now?pages"/>
    <xsl:call-template name="frame">
      <xsl:with-param name="title" select="'Pulse'"/>
      <xsl:with-param name="here" select="'/pulse'"/>
      <xsl:with-param name="again" select="2"/>
      <xsl:with-param name="body">
        <h1>
          <xsl:choose>
            <xsl:when test="empty($settled)">Not counting yet: {$pages} of {$page?warm} pages</xsl:when>
            <xsl:otherwise>{f:signed($page?now?memory - $settled?memory)} since page {f:count($settled?pages)}</xsl:otherwise>
          </xsl:choose>
        </h1>
        <p class="lead">
          <xsl:text>This is the memory that the server uses, from its first second until now. </xsl:text>
          <xsl:choose>
            <xsl:when test="empty($settled)">The first {$page?warm} pages are left out, as they also fetch what the server keeps from then on, such as room to work in. After them it says here how much has been added since, which should be next to nothing. Every page counts that anybody looks at. To have them in a second, poke it: <code>blood run cellar.poke.main</code></xsl:when>
            <xsl:otherwise>
              <xsl:variable name="since" select="$pages - $settled?pages"/>
              <xsl:text>It has made {f:count($since)} pages since then</xsl:text>
              <!-- Memory comes in lumps, so that a few pages say nothing. -->
              <xsl:if test="$since ge 10000">, which is {format-number(($page?now?memory - $settled?memory) div $since, '#,##0.0')} bytes for each</xsl:if>
              <xsl:text>. A leak would be a line that never stops climbing.</xsl:text>
            </xsl:otherwise>
          </xsl:choose>
        </p>
        <xsl:call-template name="chart"><xsl:with-param name="readings" select="$readings"/><xsl:with-param name="settled" select="$settled"/></xsl:call-template>
        <dl class="facts">
          <div><dt>Memory now</dt><dd>{f:mb($page?now?memory)}</dd></div>
          <div><dt>At the most</dt><dd>{f:mb($page?peak)}</dd></div>
          <div><dt>Open for</dt><dd>{f:span($page?now?at)}</dd></div>
          <div><dt>Pages made</dt><dd>{f:count($pages)}</dd></div>
          <div><dt>Time for a page</dt><dd>{if ($pages) then format-number($page?total_us div $pages div 1000, '0.00') || ' ms' else '-'}</dd></div>
          <div><dt>The slowest</dt><dd>{format-number($page?slowest_us div 1000, '0.00')} ms</dd></div>
          <div><dt>Pages that failed</dt><dd>{if ($page?failures) then f:count($page?failures) else 'none'}</dd></div>
        </dl>
        <p class="small">A new reading every {if ($page?every = 1) then 'second' else $page?every || ' seconds'}. For programs: <a href="/api/pulse">/api/pulse</a></p>
      </xsl:with-param>
    </xsl:call-template>
  </xsl:template>

  <xsl:template name="chart">
    <xsl:param name="readings" as="map(*)+"/>
    <xsl:param name="settled" as="map(*)?"/>
    <xsl:variable name="mb" select="1048576"/>
    <!-- A scale with round numbers, from nothing to more than the most. -->
    <xsl:variable name="most" select="max((1, max($readings?memory) div $mb * 1.15))"/>
    <xsl:variable name="step" select="(1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000)[. * 5 ge $most][1]"/>
    <xsl:variable name="step" select="($step, ceiling($most div 5))[1]"/>
    <xsl:variable name="high" select="$step * xs:integer(ceiling($most div $step))"/>
    <xsl:variable name="end" select="max((10, $readings[last()]?at))"/>
    <!-- The drawing goes from 70 to 940, and from 20 to 280. -->
    <xsl:variable name="x" select="function($at) { round(70 + 870 * $at div $end, 1) }"/>
    <xsl:variable name="y" select="function($bytes) { round(280 - 260 * $bytes div $mb div $high, 1) }"/>
    <xsl:variable name="line" select="string-join($readings ! ($x(?at) || ' ' || $y(?memory)), ' L')"/>
    <svg xmlns="http://www.w3.org/2000/svg" class="chart" viewBox="0 0 960 312" role="img" aria-label="Memory over {f:span($readings[last()]?at)}: {f:mb($readings[1]?memory)} at first, {f:mb($readings[last()]?memory)} now, and {f:mb(max($readings?memory))} at the most.">
      <defs><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="2" height="7"/></pattern></defs>
      <xsl:for-each select="0 to xs:integer($high div $step)">
        <xsl:variable name="at" select="$y(. * $step * $mb)"/>
        <path class="grid" d="M70 {$at} H940"/>
        <text x="60" y="{$at + 5}" text-anchor="end">{. * $step}{if (position() = last()) then ' MB' else ''}</text>
      </xsl:for-each>
      <path class="area" d="M{$x($readings[1]?at)} 280 L{$line} L{$x($readings[last()]?at)} 280 Z"/>
      <path class="line" d="M{$line}"/>
      <xsl:if test="exists($settled)">
        <path class="settled" d="M{$x($settled?at)} {$y($settled?memory)} H940"/>
        <circle class="settled-at" cx="{$x($settled?at)}" cy="{$y($settled?memory)}" r="4"/>
      </xsl:if>
      <circle class="now" cx="{$x($readings[last()]?at)}" cy="{$y($readings[last()]?memory)}" r="5"/>
      <text x="70" y="304">opened</text>
      <text x="{max((440, $x($readings[last()]?at)))}" y="304" text-anchor="end">now, after {f:span($readings[last()]?at)}</text>
    </svg>
  </xsl:template>

  <xsl:function name="f:mb" as="xs:string"><xsl:param name="bytes"/><xsl:sequence select="format-number($bytes div 1048576, '#,##0.0') || ' MB'"/></xsl:function>
  <xsl:function name="f:signed" as="xs:string"><xsl:param name="bytes"/><xsl:sequence select="format-number($bytes div 1048576, '+#,##0.0;-#,##0.0') || ' MB'"/></xsl:function>
  <xsl:function name="f:count" as="xs:string"><xsl:param name="n"/><xsl:sequence select="format-number($n, '#,##0')"/></xsl:function>
  <!-- 93784 seconds are "1 d 2 h". -->
  <xsl:function name="f:span" as="xs:string">
    <xsl:param name="s" as="xs:integer"/>
    <xsl:variable name="parts" select="($s idiv 86400)[. gt 0] ! (. || ' d'), ($s idiv 3600 mod 24)[. gt 0] ! (. || ' h'), ($s idiv 60 mod 60)[. gt 0] ! (. || ' min'), ($s mod 60) || ' s'"/>
    <xsl:sequence select="string-join($parts[position() le 2], ' ')"/>
  </xsl:function>

  <!-- ==== What went wrong ==== -->

  <xsl:template name="trouble">
    <xsl:call-template name="frame">
      <xsl:with-param name="title" select="$page?title"/>
      <xsl:with-param name="body">
        <div class="nothing"><h1>{$page?title}</h1><p>{$page?text}</p><p><a class="button" href="/">Back to the shelf</a></p></div>
      </xsl:with-param>
    </xsl:call-template>
  </xsl:template>
</xsl:stylesheet>
