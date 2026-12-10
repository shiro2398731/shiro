# Concern content grounds EXPRESS — 2026-12-10

## Change

- `observe_text` records a `language` concern when it hears unseen tokens.
- The concern stores those tokens.
- EXPRESS prefers tokens from the highest-tension unresolved concern;
  if that concern has no tokens, it falls back to the learned global learner.
- No phrase table and no LLM.

## Live evidence

```text
P2 cognitive heard: '你好？'
P2 cognitive expression: '你好'
P4 say: 你好
```

Observer after the round: unresolved 0, resolved 1.

## Verification

- learned expression tests 7/7
- concern tests 10/10
- full suite 124/124

## Limit

The output is still a sampled token sequence, not semantic understanding.
Habituation can resolve a concern without semantic learning; do not overclaim.
