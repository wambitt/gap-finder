# Blockchain and smart contracts

- Access control on every privileged function; ownership transfer and renounce paths
- Reentrancy guards; checks-effects-interactions; safe external calls; integer overflow handled
- Oracle/price-feed manipulation resistance; slippage and deadline parameters
- Upgradeability pattern and its risks documented; initialization protections
- Pause/emergency stop and a plan for key compromise; multisig for admin keys; timelocks
- Events emitted for state changes; gas optimization where it matters
- Comprehensive tests incl. fuzz/invariant tests; fork tests; coverage
- Independent audit before handling real value; bug bounty
- Frontend: wallet connection errors, network switching, transaction states (pending/failed/replaced), approvals UX, no private keys in client
- Off-chain components: indexer reliability, RPC fallbacks, rate limits
- Clear disclaimers and terms; jurisdictional compliance
