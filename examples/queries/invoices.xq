xquery version "3.1";

(: Invoices for orders that are JSON and books that are XML. :)
import module namespace money = "urn:example:money" at "money.xqm";

declare option output:method "html";
declare option output:indent "yes";

(: Orders below this pay for the post. :)
declare variable $free-from as xs:decimal external := 50;

let $shop := json-doc("../data/orders.json")
return
<html>
  <body>
    <h1>{$shop?shop}</h1>
    {
        for $order in $shop?orders?*
        let $lines :=
            for $line in $order?lines?*, $book in /books/book
            where $book/@id = $line?book
            return <tr><td>{$line?copies} x {string($book/title)}</td><td>{money:show($book/price * $line?copies)}</td></tr>
        where exists($lines)
        let $sum := sum(for $line in $order?lines?* return $line?copies * /books/book[@id = $line?book]/price)
        let $post := if ($sum >= $free-from) then 0 else 4.95
        order by $sum descending
        count $n
        return
        <div class="invoice">
          <h2>{$n}. {$order?customer}{if ($order?express) then " (express)" else ()}</h2>
          <table>{$lines}<tr><th>With post</th><th>{money:show($sum + $post)}</th></tr></table>
        </div>
    }
  </body>
</html>
