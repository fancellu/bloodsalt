(: Every pair of 40 values that are easily taken for each other, in every way to compare two values. `bloodsalt -saxon` has to give the same as Saxon for all of them, and
   `python tools/differential.py saxon` looks. Without `-saxon` about 300 of 38,000 are different. :)
declare namespace map = "http://www.w3.org/2005/xpath-functions/map";
declare option output:method "text";
let $v := (1, 1.0, 1e0, xs:float(1), 0.1, 0.1e0, xs:float(0.1), 16777217, xs:float(16777216), 9007199254740993, 9007199254740992, 9007199254740992e0, xs:double('NaN'), xs:float('NaN'), xs:double('INF'), xs:float('INF'), 0e0, -0e0, 16777217.0, 9007199254740993.0, 0.5, 0.5e0, 1.5,
  xs:untypedAtomic('a'), 'a', xs:anyURI('a'), xs:untypedAtomic('1'), '1', xs:dateTime('2020-01-01T00:00:00'), xs:dateTime('2020-01-01T00:00:00Z'), xs:dateTime('2020-01-01T14:00:00+14:00'), xs:date('2020-01-01'), xs:date('2020-01-01Z'), xs:time('00:00:00+14:00'), xs:time('10:00:00Z'),
  xs:hexBinary('41'), xs:base64Binary('QQ=='), xs:dayTimeDuration('PT0S'), xs:yearMonthDuration('P0M'), xs:duration('PT0S'))
let $f := map {
  'eq': function($a, $b) { $a eq $b }, 'general': function($a, $b) { $a = $b }, 'ne': function($a, $b) { $a != $b }, 'ge': function($a, $b) { $a >= $b }, 'min': function($a, $b) { string(min(($a, $b))) || (min(($a, $b)) instance of xs:double) }, 'max3': function($a, $b) { string(max((2, $a, $b))) }, 'mergekey': function($a, $b) { map:keys(map:merge((map { $a: 1 }, map { $b: 2 }, map { 'zz': 1 })))[not(string() = 'zz')] ! (. instance of xs:double, . instance of xs:float, . instance of xs:decimal) },
  'again': function($a, $b) { map:keys(map:put(map:remove(map { $a: 1, 'x': 2, 'y': 3 }, $b), $b, 2)) ! (string(), . instance of xs:double) },
  'lt': function($a, $b) { $a lt $b }, 'le': function($a, $b) { $a <= $b },
  'deep-equal': function($a, $b) { deep-equal($a, $b) }, 'distinct': function($a, $b) { count(distinct-values(($a, $b))) }, 'index-of': function($a, $b) { count(index-of(($a, 'zz'), $b)) },
  'group': function($a, $b) { count(for $x in ($a, $b) group by $x return 1) }, 'switch': function($a, $b) { switch($a) case $b return 1 default return 2 },
  'map1': function($a, $b) { map:contains(map { $a: 1 }, $b) }, 'map3': function($a, $b) { map:contains(map { $a: 1, 'x': 2, 'y': 3 }, $b) }, 'merge': function($a, $b) { map:size(map:merge((map { $a: 1 }, map { $b: 2 }))) },
  'big': function($a, $b) { map:contains(map:merge((map { $a: 1 }, (100 to 120) ! map { .: . })), $b) },
  'put1': function($a, $b) { map:keys(map:put(map { $a: 1 }, $b, 2)) ! (. instance of xs:double, . instance of xs:float, . instance of xs:decimal) }, 
  'put3': function($a, $b) { map:keys(map:put(map { $a: 1, 'x': 2, 'y': 3 }, $b, 2))[not(string() = ('x', 'y'))] ! (. instance of xs:double, . instance of xs:float, . instance of xs:decimal) }, 
  'putbig': function($a, $b) { map:keys(map:put(map:merge((map { $a: 1 }, (100 to 120) ! map { .: . })), $b, 2))[try { not(. = (100 to 120)) } catch * { true() }] ! (. instance of xs:double, . instance of xs:float, . instance of xs:decimal) },
  'max': function($a, $b) { string(max(($a, $b))) || (max(($a, $b)) instance of xs:double) }, 'sort': function($a, $b) { sort(($b, $a)) ! string() }, 'sum': function($a, $b) { sum(($a, $b)) ! (string(), . instance of xs:double, . instance of xs:float) }
}
for $n in ('eq', 'general', 'ne', 'ge', 'min', 'max3', 'mergekey', 'again', 'lt', 'le', 'deep-equal', 'distinct', 'index-of', 'group', 'switch', 'map1', 'map3', 'merge', 'big', 'put1', 'put3', 'putbig', 'max', 'sum'), $i in 1 to count($v), $j in 1 to count($v)
(: Saxon is not of one mind here: see "Not even then" in docs/SAXON.md. :)
where not($n = ('merge', 'mergekey', 'big', 'putbig') and $v[$i] instance of xs:hexBinary and $v[$j] instance of xs:base64Binary)
  and not($n = ('merge', 'mergekey', 'big', 'putbig') and $v[$i] instance of xs:base64Binary and $v[$j] instance of xs:hexBinary)
  and not($n = ('map1', 'put1') and $v[$i] instance of xs:time and $v[$j] instance of xs:time) and not($n = 'sum' and $v[$i] instance of xs:duration)
let $r := try { string-join($f($n)($v[$i], $v[$j]) ! string(), ' ') } catch * { local-name-from-QName($err:code) }
return string-join(($n, $i, $j, serialize($v[$i], map { 'method': 'adaptive' }), serialize($v[$j], map { 'method': 'adaptive' }), $r), '&#9;') || '&#10;'
