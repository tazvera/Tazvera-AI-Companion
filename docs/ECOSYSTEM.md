# Tazvera Chain and Wallet knowledge

The companion may answer about the chain and the wallet **only from a fact that
carries a source**. That rule is the whole point: a wrong fee or a wrong security
instruction costs someone money, and a small model will invent both.

## Topics

| Topic | What belongs there |
| --- | --- |
| `network` | what the chain is, how it runs, what a node does |
| `transactions` | how a transfer works, what a signature means, confirmation |
| `security` | keys, seed phrases, what never to share |
| `fees` | what a transaction costs and why |
| `wallet` | what the wallet does and will not do |
| `official` | what is officially true today |
| `unfinished` | what is not built yet, stated plainly |

`official` and `unfinished` are separate on purpose: saying what is not built is
part of being useful, and it stops the companion promising what does not exist.

## Adding a fact

```
POST /ecosystem/facts
{
  "topic": "fees",
  "title": "Transaction fee",
  "body": "A transfer costs the network fee shown in the wallet before you confirm.",
  "source": "Tazvera docs, fees page"
}
```

No source, no storage: the request is refused with the field named.

## Pasting a whole page at once

`docs/ecosystem_template.json` has one entry per topic in the exact shape
`POST /ecosystem/import` expects. Replace the example lines with your own text
and source, then send the file as the request body.

Every entry is still checked: an entry without a source is refused and named in
the response, and the rest of the batch is stored.

## Seeing what is missing

```
GET /ecosystem/coverage
```

It lists the counts per topic and every topic still empty. When a topic is empty
the companion says it has no documented answer — it does not fill the gap from
its own weights.

## What this does not do

- It does not write chain facts itself. Every entry comes from you, with a source.
- It does not read a block explorer or a node to answer a question.
- It does not move, sign or hold anything.
