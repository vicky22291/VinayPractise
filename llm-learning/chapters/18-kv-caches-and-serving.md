# 18. KV caches and serving

A key/value (KV) cache saves each layer's earlier keys and values for the same causal prefix.

```mermaid
%% Cache correctness requires unchanged prefix semantics, causal visibility, and position offsets.
flowchart LR
    P["Prompt"]:::client -->|"prefill every layer"| C[("Layer KV caches")]:::cache
    N["New token plus correct position"]:::client -->|"new query, key, value"| A["Attention to permitted prefix"]:::service
    C -->|"earlier keys and values"| A
    A -->|"logits"| D["Select next token"]:::decision
    A -->|"append new K and V"| C
    D -->|"next iteration"| N
    classDef client fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef cache fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

## 18.1 Prefill and decode do different work

Prefill processes the prompt and creates representations for its positions. During generation, the new position attends to the allowed earlier positions. In a causal decoder, earlier positions' keys and values remain valid for that same unchanged prefix. Saving them avoids recalculating those projections and earlier hidden states at every generation step.

The cache stores keys and values for each layer, not final answers. A new query still compares with the permitted cached keys and mixes cached values. Decode attention cost therefore still depends on context length. Cache reuse removes repeated work; it does not make an arbitrarily long context free.

Training's activation checkpointing is a different mechanism. It deliberately discards some intermediates and recomputes them for backward. Inference KV caching retains a particular subset to avoid repeated forward work. Similar words such as 'checkpoint' and 'cache' can obscure opposite resource choices.

## 18.2 Position and visibility are correctness conditions

A new token's position must reflect the length of the cached prefix. Starting learned position ids at zero for every incremental call changes the model. For rotary embeddings, query/key rotation positions also need the correct offsets. Chunked prefill must preserve the same causal rule across old and new keys.

For a current chunk of q tokens and p cached positions, query row i may read key indices through p+i. An ordinary q by q lower triangle alone is insufficient if applied without the cache offset. It can be correct for a special one-token path with an appropriate all-prefix rule, but general incremental code needs the actual absolute positions.

Our decoder's smoke check compares cached and uncached logits on a synthetic prefix under evaluation mode. It uses learned positions and refuses to exceed its configured maximum context. It does not silently slide the context and reuse invalid absolute positions. Sliding-window models require their own deliberate design.

## 18.3 Worked cache ledger

A simplified dense cache size is:

```
bytes = 2 * layers * batch * cached_tokens * KV_heads * head_width * bytes_per_value
```

The leading 2 accounts for keys and values. In ordinary multi-head attention, KV_heads equals query-head count. Grouped-query attention shares fewer key/value heads among more query heads, changing this cache term and the model architecture. Multi-query attention uses one key/value head.

For a synthetic configuration of 12 layers, batch 1, 1,024 cached tokens, 4 KV heads, head width 64, and two-byte values, the formula gives 12,582,912 bytes, or 12 MiB. That is payload arithmetic. It excludes page tables, fragmentation, temporary tensors, model weights, and other runtime state.

Weight quantization and cache quantization are separate. Reducing weight-file size does not reduce a full-precision KV cache automatically. Long requests or many concurrent sequences can make cache residency the relevant constraint.

## 18.4 Prefill is compute-bound, decode is memory-bound

Sections 18.4 to 18.9 follow S14, the latest CME295 lecture on LLM (large language model) systems, and the CS229 attention-variants lecture S19. S14 opens its inference half with a quiz [S14 1:10:08 to 1:11:06]. Which request finishes first: a 10-token prompt asking for a 10,000-token output, or a 10,000-token prompt asking for a 10-token output? The long output is slower. Prefill processes every prompt position in parallel, while decode produces one token at a time.

S14 splits a request's latency into queueing behind other requests, prefill, and decode, and names three metrics [S14 1:11:20 to 1:13:54]:

- TTFT (time to first token) covers queueing and prefill.
- TPOT (time per output token) is the steady decode rate that a user feels while text streams.
- TTLT (time to last token) also depends on how much the model chooses to write. A reasoning model or a request for a long story raises it without the system being slow.

Infrastructure teams watch TTFT and TPOT and set budgets on them, with a cost budget alongside [S14 1:15:48 to 1:16:22]. Prices follow the same split. Output tokens cost about five times input tokens "empirically", though no law fixes the ratio [S14 1:15:17 to 1:15:28]. Input that hits a provider's cache costs about one tenth of fresh input [S14 1:23:35 to 1:24:25].

The roofline of Section 13.9 explains the asymmetry. Decoding one token for one sequence multiplies each weight once, about 1 FLOP per byte, far below a ridge of hundreds or thousands of FLOPs per byte. Prefill of a long prompt reuses each weight read across thousands of positions and can sit above the ridge [S14 1:21:42 to 1:22:20]. Worked arithmetic, lower bound only: S14's 100-billion-parameter model at 2 bytes per parameter holds 200 GB of weights in HBM (high-bandwidth memory). If one decode step must stream all of them at S14's order of 1 TB/s, the step takes at least 200 / 1,000 = 0.2 s, whatever the compute peak. Real deployments split such a model across devices, so this is an illustration of the bound, not a measurement.

Batching is the main lever. When B sequences decode together, one weight read serves B rows, so arithmetic intensity grows roughly in proportion to B while it stays below the ridge. The KV cache does not amortize this way, because each sequence reads its own keys and values. S19 makes the consequence concrete. The cache of one long sequence can fill most of a graphics processing unit's (GPU's) memory, or you "can save like 10 sequences or maybe 100 sequences", which caps the batch and keeps decode memory-bound [S19 5:46 to 7:16]. Sections 18.5 to 18.9 attack that cap.

```mermaid
%% One request's timeline: prefill sets time to first token, decode sets time per output token.
flowchart LR
    Q["Queue behind other requests"]:::queue -->|"admitted"| P["Prefill: all prompt positions at once"]:::service
    P -->|"first token, TTFT"| D["Decode step: one token per sequence"]:::critical
    D -->|"append K and V"| C[("KV cache")]:::cache
    C -->|"read whole prefix every step"| D
    W[("Weights in HBM")]:::store -->|"read every step"| D
    D -->|"stop token, TTLT"| O["Response"]:::client
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef cache    fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#111
    classDef queue    fill:#cffafe,stroke:#0891b2,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
```

The decode step is red because it is the hot path. It repeats for every output token and is limited by bytes read, not by arithmetic.

## 18.5 Shrinking the cache: multi-query, grouped-query, and latent attention

Only keys and values need caching. At decode time only the current query is needed, while keys and values are needed for the whole prefix. So the incentive is to reduce key and value heads, not query heads [S19 18:19 to 19:21].

Grouped-query attention (GQA) keeps n_h query heads but only n_g key/value groups, with n_h = tau x n_g [S19 8:42 to 11:03]. Query head j uses group g(j) = floor((j - 1) / tau) + 1 [S19 12:17 to 15:12]. S19's example: n_g = 2 and n_h = 100 give tau = 50, so heads 1 to 50 share one set of keys and values and heads 51 to 100 share the other [S19 11:33 to 11:45]. With n_g = n_h this is ordinary multi-head attention. With n_g = 1 it is multi-query attention (MQA), which stores the least but was found too aggressive, so later models use larger groups [S19 20:54 to 22:36]. S14 makes the same point with h = 24 query heads and g = 2 groups: the cache shrinks by 1 - 2/24, which S14 states as "91% less memory". Moving g close to h gives only marginal quality gains [S14 1:28:16 to 1:30:37]. The group count is an architecture choice made before pretraining by ablation. It is not a serving switch.

```mermaid
%% Grouped-query attention: four query heads share two key/value groups, so only two groups are cached.
flowchart LR
    Q1["Query head 1"]:::service -->|"reads group A"| GA["Key/value group A"]:::cache
    Q2["Query head 2"]:::service -->|"reads group A"| GA
    Q3["Query head 3"]:::service -->|"reads group B"| GB["Key/value group B"]:::cache
    Q4["Query head 4"]:::service -->|"reads group B"| GB
    GA -->|"cached per token"| C[("Cache: 2 groups, not 4 heads")]:::store
    GB -->|"cached per token"| C
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef cache    fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#111
```

Worked arithmetic with Section 18.3's formula: 12 layers, batch 1, 1,024 cached tokens, head width 64, and 2-byte values. One key/value head costs 2 x 12 x 1 x 1,024 x 64 x 2 = 3,145,728 bytes, or 3 MiB.

| Attention layout | KV heads | Cache |
|---|---|---|
| Multi-head, h = 24 | 24 | 72 MiB |
| Grouped-query, g = 2 | 2 | 6 MiB |
| Multi-query | 1 | 3 MiB |

1 - 6/72 = 0.917, which matches S14's "91%".

Multi-head latent attention (MLA; S14 says "multi-latent attention") goes further. Instead of storing 2g vectors per token, it stores one small latent vector shared by all heads and by both keys and values. Learned up-projections rebuild keys and values from it, a low-rank factorization in the spirit of LoRA (low-rank adaptation) in Chapter 15 [S14 1:30:41 to 1:32:29]. *Authored note:* in DeepSeek's design the cache also holds a small separate key component that carries the rotary position signal, because rotary position embeddings cannot be folded into the shared up-projection. So the per-token cache is the latent plus that positional key, still far smaller than 2g full vectors.

Sliding-window attention bounds a different cost. Each query attends only to the last w positions, so compute is T x w instead of T x T, and stacking l layers lets information travel l x w positions back [S19 25:58 to 29:44]. S19's numbers: with T = 1,000,000 and w = 1,000, worked arithmetic gives 10^9 scores instead of 10^12. *Authored note:* a pure sliding-window layer needs to cache only its last w positions, so its cache stops growing with T. S19 warns that window-only attention forgets long context [S19 29:51 to 30:18]. As Section 18.2 said, sliding-window models need their own position and cache design.

## 18.6 Serving several requests

A server groups work from multiple requests to use the device efficiently. Static batches wait for a fixed group; continuous batching can admit and retire sequences as they progress (Section 18.7). Variable prompt and output lengths create scheduling and memory-management decisions. Paged cache allocation can reduce wasted contiguous storage without changing the logical attention values (Section 18.8).

Measure time to first token, time per subsequent output token, total latency, throughput, and memory under a defined request mix. Report whether tokenization, queueing, retrieval, and network transport are included. A single short warmed request is not a service-level latency distribution.

Sharing an identical prompt prefix can save computation, but the cache key must identify model revision, tokenizer/template, effective prefix, and execution conventions. A production system also needs correct tenant and authorization isolation. Cached computations must not accidentally expose another user's private context.

## 18.7 Continuous batching

S14 leaves batching out of scope [S14 1:11:39 to 1:11:43]. This section is an *authored supplement*. A static batch starts a fixed group of requests together and runs until its longest member finishes. Worked arithmetic: four requests that need 10, 20, 30, and 100 output tokens occupy 4 slots for 100 decode steps, 400 slot-steps. Only 10 + 20 + 30 + 100 = 160 do useful work, so utilization is 40 percent. Three slots sit idle after their requests end.

Continuous batching, also called iteration-level scheduling, makes the decision after every decode step. Finished sequences leave immediately. Waiting requests are admitted into the freed slots, with their prefill scheduled into the next steps. The batch stays full as long as requests are waiting. Two limits remain:

- **Memory.** A request can be admitted only if its KV cache can grow. Assume for now that cache memory is handed out in fixed-size blocks from a shared free pool, each block holding the keys and values of a fixed number of tokens. Section 18.8 explains how those blocks are mapped to sequences. This makes cache allocation part of the scheduler.
- **Interference.** A long prefill in the same step delays the decode tokens of every running request and raises their TPOT. Splitting prefill into chunks bounds that delay but lengthens the new request's TTFT. This is a direct trade between the two metrics of Section 18.4.

```mermaid
%% An iteration-level scheduler: admit, step, retire, and free cache blocks after every decode step.
flowchart LR
    W["Waiting requests"]:::queue -->|"oldest first"| A{"Enough free cache blocks"}:::decision
    A -->|"yes, admit"| R["Running set"]:::service
    A -->|"no, keep waiting"| W
    R -->|"one model step"| S["Prefill chunks plus one decode token each"]:::critical
    S -->|"stop token or limit"| F["Retire and stream result"]:::client
    F -->|"release blocks"| B[("Free block pool")]:::cache
    B -->|"capacity signal"| A
    S -->|"still generating"| R
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef cache    fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#111
    classDef queue    fill:#cffafe,stroke:#0891b2,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

## 18.8 Paged attention and block tables

Providers advertise a maximum output length. A naive allocator reserves a contiguous region for that maximum when a request arrives. Most completions are much shorter, so the reserved tail is "not being used, but at the same time not being usable" by other requests [S14 1:24:52 to 1:26:18]. That is fragmentation.

Paged attention allocates the KV cache in fixed blocks of B tokens. A per-request lookup table records which physical block holds each logical block, so attention knows where to write new keys and values and where to read old ones [S14 1:26:21 to 1:27:46]. B is a trade-off. If it is too small, the metadata grows. If it is too large, fragmentation returns inside each block. S14 gives B = 16 as the typical order of magnitude. Waste then happens "at the block level rather than the whole memory level" [S14 1:27:00 to 1:27:54].

Worked arithmetic with Section 18.3's synthetic configuration (12 layers, 4 KV heads, head width 64, 2-byte values): one token's cache costs 2 x 12 x 4 x 64 x 2 = 12,288 bytes, so a 16-token block is 196,608 bytes, or 192 KiB. Take a request with a 50-token prompt and a 2,048-token output limit that stops after 30 tokens:

| Allocator | Slots held | Slots used | Slots wasted |
|---|---|---|---|
| Contiguous, reserve the maximum | 50 + 2,048 = 2,098 | 80 | 2,018, about 96 percent, about 23.6 MiB |
| Paged, B = 16 | 5 blocks = 80 | 80 | 0 |

At 81 tokens the paged request holds 6 blocks and wastes 15 slots. A paged request never wastes more than B - 1 = 15 slots.

```mermaid
%% Block tables map each request's logical cache blocks to physical blocks, and a shared prefix maps to the same block.
flowchart LR
    RA["Request A: logical blocks 0, 1, 2"]:::client -->|"lookup"| T["Block tables"]:::service
    RB["Request B: logical blocks 0, 1"]:::client -->|"lookup"| T
    T -->|"A0 and B0, same prefix"| P7[("Physical block 7, shared")]:::cache
    T -->|"A1"| P2[("Physical block 2")]:::cache
    T -->|"A2"| P9[("Physical block 9")]:::cache
    T -->|"B1"| P4[("Physical block 4")]:::cache
    F[("Free pool")]:::store -->|"next block on demand"| T
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef cache    fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#111
```

*Authored supplement.* PagedAttention was introduced with vLLM, an open-source serving engine. S14 describes the mechanism without naming either. The table also allows prefix sharing. Two requests with the same system prompt can point their first logical blocks at the same physical blocks, tracked by reference counts. A request that must write into a shared, partly filled block first copies it (copy-on-write). This is the mechanism behind the cross-turn and system-prompt caching that S14 prices at about one tenth [S14 1:14:23 to 1:14:49; 1:23:35 to 1:24:25]. Section 18.6's isolation rule applies: a shared block must be keyed by model revision, tokenizer and template, the exact prefix, and the tenant.

## 18.9 Speculative decoding

Decode is slow because it is sequential, while verifying many tokens in parallel is cheap, as in prefill or training. Speculative decoding uses both facts [S14 1:32:58 to 1:34:18]. A small draft model proposes the next k tokens d_1 to d_k. The large target model scores all of them in one forward pass. Each draft token is then accepted or rejected [S14 1:34:26 to 1:35:06]:

```
accept draft token x with probability  min(1, T(x) / D(x))
on rejection, sample from the residual  p_res(x) = max(0, T(x) - D(x)) / sum_x' max(0, T(x') - D(x'))
```

Here T is the target's next-token distribution and D the draft's. If the target is at least as confident as the draft, the token is always accepted. Otherwise it is accepted with the ratio of probabilities. S14 proves on the board that the emitted token is distributed exactly as T(x) [S14 1:36:23 to 1:44:08]. The accepted mass is min(D(x), T(x)), and the rejection branch adds max(0, T(x) - D(x)). Their sum is T(x) in both cases, D above T or T above D. Speculative decoding therefore speeds up sampling without changing the output distribution.

Worked arithmetic on a three-token vocabulary with T = (0.5, 0.3, 0.2) and D = (0.2, 0.6, 0.2):

| Token | T | D | Accept probability | Accepted mass min(D, T) | Residual max(0, T - D) |
|---|---|---|---|---|---|
| a | 0.5 | 0.2 | 1 | 0.2 | 0.3 |
| b | 0.3 | 0.6 | 0.5 | 0.3 | 0 |
| c | 0.2 | 0.2 | 1 | 0.2 | 0 |

The draft is accepted with probability 0.7. On rejection, the normalized residual is (1, 0, 0), so the token is a. The output probabilities are 0.2 + 0.3 = 0.5 for a, 0.3 for b, and 0.2 for c: exactly T.

The target pass that verifies k tokens also produces the distribution for the next position, so if every draft token is accepted, one more token comes "for free" [S14 1:44:19 to 1:44:35]. A rejection ends the round, and every draft token after it is wasted work [S14 1:44:39 to 1:44:55]. So the draft should match the target closely. S14 names two ways: train the draft by knowledge distillation from the target, or use multi-token prediction, where one model has k output heads that draft and its first head verifies [S14 1:45:02 to 1:45:52].

*Authored supplement: expected speedup.* Assume each draft token is accepted independently with rate alpha. Then one round emits on average:

```
E[tokens per target pass] = (1 - alpha^(k+1)) / (1 - alpha)
speedup ~ E[tokens] / (k * c + 1)        c = cost of one draft step relative to one target step
```

Worked arithmetic:

| alpha | k | c | Tokens per target pass | Speedup |
|---|---|---|---|---|
| 0.7 | 4 | 0.05 | 2.77 | about 2.3x |
| 0.8 | 4 | 0.05 | 3.36 | about 2.8x |
| 0.5 | 8 | 0.05 | 2.00 | about 1.4x |

The 0.7 row uses the acceptance rate from the table above. A long draft with low acceptance mostly buys wasted work. The method pays because decode is memory-bound. Verifying k + 1 positions reads the weights once, the same bytes as decoding one token, so the extra FLOPs are nearly free until the pass approaches the ridge of Section 13.9.

```mermaid
%% One speculative decoding round: draft k tokens, verify in one target pass, accept a prefix, resample on rejection.
flowchart LR
    D["Draft model proposes k tokens"]:::service -->|"k candidate tokens"| V["Target scores k plus 1 positions in one pass"]:::service
    V -->|"T and D at each position"| A{"Accept with min of 1 and T over D"}:::decision
    A -->|"all k accepted"| B["Emit k tokens plus one bonus token"]:::client
    A -->|"rejected at position i"| R["Sample position i from residual"]:::service
    R -->|"tokens after i"| X["Discarded draft work"]:::critical
    R -->|"emit i tokens"| N["Next round"]:::client
    B -->|"continue"| N
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

## 18.10 What the practical establishes

P11 checks output equivalence for the exact teaching model and reports cache payload entries. It can also time both paths, but small Python implementations and device synchronization can dominate results. A structural correctness check is stronger than a noisy timer for the claim that cache offsets were implemented correctly.

The practical is not a production scheduler, paged allocator, speculative decoder, fused kernel, or load test. Those require realistic workloads and a suitable serving runtime. The trade-off is retained context memory in exchange for avoided repeated forward work. Chapter 19 places the running model inside a larger system where retrieval and tools add another set of correctness boundaries.

## 18.11 Exercises

Work through [Practical 11: Cached inference](../practicals/11-cached-inference.md) at the checkpoint specified there. These are authored exercises; their empirical outcomes are not reference lecture results.

1. Why does a KV cache avoid repeated work without making attention cost independent of context length?
2. Which axes and representation bytes belong in a KV-cache payload estimate?
3. Why is cached/uncached logit agreement a necessary check before a speed comparison?
4. With Section 18.3's configuration and 1,024 cached tokens, compute the cache for 24, 2, and 1 key/value heads. What does the model give up at each step, and when is that choice made?
5. A request has a 200-token prompt and a 4,096-token output limit, and it stops after 37 tokens. Compare a contiguous maximum-length reservation with 16-token pages: slots held, used, and wasted.
6. For T = (0.6, 0.3, 0.1) and D = (0.3, 0.3, 0.4), compute each token's acceptance probability, the overall acceptance rate, and the residual distribution. Check that the output distribution equals T.
7. With acceptance rate 0.6 and a draft step costing 0.1 of a target step, compare k = 2 and k = 6 with the expected-token formula. Which is faster, and why does decode being memory-bound matter to the answer?

## 18.12 Further reading

Read the assigned sections of **S14, S19, S02, S13** in [the source map](../sources.md#chapter-reading-map).

---

[Previous chapter](17-quantization-and-qlora.md) | [Contents](../curriculum.md) | [Next chapter](19-retrieval-tools-and-compound-systems.md)
