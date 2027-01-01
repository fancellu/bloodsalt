(: What a report does: filter, group, sort, and build a table. :)
<table>{
    for $o in /orders/order
    let $sum := xs:decimal($o/price) * xs:integer($o/qty)
    where $sum > 1000
    group by $region := $o/@region
    let $total := sum($sum)
    order by $total descending, $region
    count $n
    return <tr n="{$n}"><td>{string($region)}</td><td>{count($o)}</td><td>{$total}</td></tr>
}</table>
