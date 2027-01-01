module namespace money = "urn:example:money";

(: 1234.5 becomes € 1,234.50. :)
declare function money:show($amount as xs:double) as xs:string {
    "€ " || format-number($amount, "#,##0.00")
};
