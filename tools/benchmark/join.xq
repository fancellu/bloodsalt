(: The first 1,500 orders, and for each all others of the same customer. :)
<pairs>{
    for $a in subsequence(/orders/order, 1, 1500), $b in subsequence(/orders/order, 1, 1500)
    where $a/cust = $b/cust and $a/@id != $b/@id
    return <pair a="{$a/@id}" b="{$b/@id}"/>
}</pairs>
