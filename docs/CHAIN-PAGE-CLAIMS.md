# What the chain page must never claim

The chain page reports what our own facts say, and how old those facts are. It is
not a live feed, not an audit, and not a promise.

## Never say

| Claim | Why not |
| --- | --- |
| live, real-time, streaming | The page is a reading, not a feed. It says how old it is instead. |
| audited, security-audited | No audit has been done. |
| mainnet ready, production ready | Not true today. |
| verified, confirmed by the network | We report our facts, not consensus. |
| guaranteed, always, never fails | Nothing here is guaranteed. |
| price, value, profit, APY | The wallet is read-only and this project does not advise on money. |
| we sent / we transferred | No signing, no sending. |

## Always say

- When the reading was taken, and that it is old when it is old.
- That a topic with no sourced fact has none.
- That the wallet is read-only.

## How this is enforced

`chain_page.FORBIDDEN_CLAIMS` holds the words; a test renders the page and fails if
any of them appears. Adding a word to that tuple is the whole change.
