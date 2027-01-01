(: Averages over ten orders at a time, by functions of its own. :)
declare function local:mean($v as xs:double*) as xs:double { sum($v) div count($v) };
<means>{
    for tumbling window $w in /orders/order
        start at $s when true()
        only end at $e when $e - $s = 9
    return <m from="{$w[1]/@id}">{round(local:mean($w/price ! number()), 2)}</m>
}</means>
