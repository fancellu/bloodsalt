(: Every node of the document, built again by a function. :)
declare function local:copy($n as node()) as node() {
    typeswitch ($n)
        case element() return element {node-name($n)} {$n/@*, for $c in $n/node() return local:copy($c)}
        default return $n
};
local:copy(/orders)
