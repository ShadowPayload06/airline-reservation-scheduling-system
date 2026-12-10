(: External XQuery, for BaseX with the exported ticket as the context document. :)
for $t in /ticket return <route>{concat($t/origin,' to ',$t/destination)}</route>
