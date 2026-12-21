# The wallet, read-only

Two projects, one direction: the companion may **look**, it may never move money.

## On the wallet side (tazvera-wallet, PR #417, merged)

`GET /api/wallet-balance?net=bnb&address=0x…` returns:

```json
{ "balance": "1.5", "symbol": "BNB", "source": "bsc-dataseed.binance.org",
  "net": "bnb", "address": "0x…", "read_only": true }
```

It needs one environment variable per network on Vercel:

| Network | Variable |
| --- | --- |
| Shardeum | `RPC_SHARDEUM` |
| Shardeum testnet | `RPC_SHARDEUM_TESTNET` |
| BNB | `RPC_BNB` |
| BNB testnet | `RPC_BNB_TESTNET` |
| Sepolia | `RPC_SEPOLIA` |

A network without its variable answers `503` and names the variable. No key, no
signing, no write path.

## On the companion side

Three settings, and the wallet is connected:

```
WALLET_READ_URL=https://<your-wallet-host>/api/wallet-balance
WALLET_ADDRESS=0x…
WALLET_NET=bnb
```

What changes when they are set:

- `/wallet` shows the balance, the network and the time it was read;
- the ☰ menu gains the same line;
- `/selfcheck` reports the wallet as working instead of missing;
- a chat that asks about the balance gets the real number, marked read-only;
- a balance is cached for fifteen seconds, and a failed read is not cached.

## What stays impossible, by design

- No seed, no private key, no signing anywhere in the companion.
- No send, no swap, no approval of a transfer.
- The words "read-only" appear in every surface that shows a number.
