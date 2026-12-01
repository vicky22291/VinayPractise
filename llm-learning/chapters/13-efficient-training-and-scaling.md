# 13. Efficient training and scaling

Efficiency methods save different resources and should be chosen against a measured bottleneck.

```mermaid
%% A useful training-memory ledger separates parameter, optimizer, and activation state.
flowchart LR
    M["Training memory"]:::client -->|"weights and gradients"| P[("Parameter state")]:::store
    M -->|"moment buffers and copies"| O[("Optimizer state")]:::store
    M -->|"saved forward tensors"| A["Activations"]:::cache
    P -->|"lower precision or sharding"| E["Efficiency choices"]:::decision
    O -->|"sharding or fewer trainable weights"| E
    A -->|"recompute, smaller microbatch, fused kernels"| E
    E -->|"measure cost and quality"| R["Controlled comparison"]:::service
    classDef client fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef cache fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

## 13.1 First name the scarce resource

An optimization can save parameter storage, optimizer memory, activation memory, communication, arithmetic, or memory traffic. These are different bottlenecks. A method that reduces one can increase another. Before choosing an implementation, name the measured constraint and the quality/result budget that must remain acceptable.

Parameters are only part of training memory. You may also store gradients, optimizer buffers, master-weight copies, activations retained for backward, temporary workspaces, and runtime overhead. Inference replaces much of that state with a different pattern, including key/value caches. Do not use the size of a model file as a universal memory estimate.

For a simplified 32-bit floating-point (FP32) Adam-style training example with N parameters, weights use 4N bytes, gradients 4N, and two FP32 moment buffers 8N. That is 16N bytes before activations or overhead. This is conditional arithmetic, not a measured process footprint. Mixed-precision systems may add or alter copies, so their memory must be accounted for according to the actual implementation.

## 13.2 Floating-point formats and mixed precision

A floating-point format divides its bits between sign, exponent, and significand. Exponent bits affect range; significand bits affect local precision. FP16 and BF16 both use 16 bits but have different ranges and precision. Merely saying 'half precision' conceals that distinction.

Mixed-precision training executes selected operations in a lower-precision format while retaining sensitive reductions or optimizer state in a suitable higher precision. Loss scaling is useful in some FP16 training paths to keep small gradients representable. BF16's exponent range changes the need for that mechanism. Neither format makes all numerical problems disappear.

A cast changes stored numerical representation. Mixed-precision execution, integer quantization, and low-rank adaptation are separate ideas. Chapter 17 derives quantization; Chapter 15 changes which parameters are trainable. Combining techniques requires accounting for each mechanism rather than treating all memory savings as one trick.

## 13.3 Activation memory and gradient accumulation

Activation checkpointing saves fewer intermediate tensors and recomputes selected forward operations during backward. It trades additional computation for lower retained activation memory. Efficient attention kernels improve how attention is calculated and stored, often avoiding an explicit full score matrix. They need not change the mathematical attention function. Section 13.10 derives one such kernel, FlashAttention.

Gradient accumulation reduces the microbatch that must be present at once while combining several gradients into one optimizer update. It does not reduce the total examples or tokens in the chosen effective batch. Correct supervised-token weighting is still necessary. It can also change throughput, so compare wall time and token counts rather than only whether the run fits.

A synthetic memory ledger should list parameter dtype, gradient dtype, optimizer copies, approximate activation axes, and the sequence/batch settings. Validate that ledger against the actual runtime before making a deployment claim.

## 13.4 Data parallelism and sharding

Ordinary data parallel training replicates the model across devices, divides examples, and synchronizes gradients. Sharded optimizers and fully sharded data parallel systems partition some parameter, gradient, or optimizer state. Tensor and pipeline parallelism divide model computation in other ways. Each method introduces communication and scheduling choices. Sections 13.6 to 13.8 work through each method with memory and communication arithmetic.

Our local decoder implements none of these distributed systems. Their place in the course is conceptual: understand what state is replicated or partitioned, when communication occurs, and which failure/restart state must be saved. Reading a distributed-memory estimate is not the same as having tested a distributed training job.

## 13.5 Why one device is not enough

Sections 13.5 to 13.10 follow S14, the latest CME295 lecture on LLM (large language model) systems, plus the CS229 attention-variants lecture S19 for mixture of experts. S14 opens with a short calculation [S14 6:48 to 7:47]. Its example GPU (graphics processing unit), NVIDIA's H200, has 141 GB of memory. A model with 100 billion parameters stored in FP16, at 2 bytes per parameter, needs 200 GB for its weights alone. The weights do not fit before training adds activations, gradients, and optimizer states [S14 8:12 to 8:19]. Activations grow with model size, sequence length, and batch size [S14 52:30 to 53:16]. S14 then asks two questions that organize the rest of this chapter: how do we make the model fit, and how do we make it fast [S14 8:58 to 9:05]?

*Authored ledger.* S14 gives only the 2-byte weight figure. One common mixed-precision Adam accounting adds the rest per parameter:

| State | Format | Bytes per parameter |
|---|---|---|
| Weights used in forward and backward | BF16 | 2 |
| Gradients | BF16 | 2 |
| Master weights | FP32 | 4 |
| Adam first moment | FP32 | 4 |
| Adam second moment | FP32 | 4 |
| Total before activations | | 16 |

Worked arithmetic: 100 billion parameters x 16 bytes = 1,600 GB of state. 1,600 / 141 is about 11.3, so even perfect sharding needs at least 12 such GPUs before a single activation is stored. Section 13.1's FP32 ledger also reached 16 bytes per parameter, by a different route. Always rebuild the ledger for the actual implementation.

## 13.6 Data parallelism, ZeRO stages, and FSDP

Data parallelism splits the batch. Each device runs forward and backward on its own slice, then the devices synchronize gradients before the update [S14 54:41 to 57:06]. Plain data parallelism keeps a full copy of parameters, gradients, and optimizer state on every device. That is a lot of redundant memory [S14 55:11 to 55:30].

ZeRO (Zero Redundancy Optimizer) removes the duplicates by partitioning them across devices. S14 lists what can be sharded in order: optimizer state, then gradients, then parameters [S14 55:42 to 56:10]. When a device needs parameters it does not hold, it fetches them from the others. That adds communication; it "is not a free lunch" [S14 56:14 to 56:42]. ZeRO is still data parallelism, not model parallelism, because each device computes the full model on its own sub-batch [S14 58:06 to 59:49]. What travels is state, not activations: gradients are still reduced across devices, and with parameters sharded (ZeRO-3) each layer's parameters are also gathered just before that layer runs. The fetches cost time, but the choice is "between not being able to train it versus training it slowly" [S14 1:00:00 to 1:00:17].

The three cumulative stages are usually called ZeRO-1, ZeRO-2, and ZeRO-3. S14 names only ZeRO-3 [S14 1:09:10]. Worked arithmetic for S14's 100-billion-parameter model with the 16-byte ledger of Section 13.5, on D devices:

| Scheme | Bytes per parameter on each device | D = 8 | D = 64 |
|---|---|---|---|
| Plain data parallel | 2 + 2 + 12 = 16 | 1,600 GB | 1,600 GB |
| ZeRO-1: shard optimizer state | 2 + 2 + 12/D | 550 GB | 418.75 GB |
| ZeRO-2: also shard gradients | 2 + (2 + 12)/D | 375 GB | about 222 GB |
| ZeRO-3: also shard parameters | 16/D | 200 GB | 25 GB |

Only ZeRO-3 on 64 devices fits under 141 GB. It leaves 116 GB per device for activations, temporary buffers, and the parameters gathered for the current layer.

*Authored supplement: the collectives.* Plain data parallelism sums gradients with an all-reduce. A ring all-reduce sends about 2(D-1)/D times the gradient size from each device. ZeRO-2 swaps the all-reduce for a reduce-scatter, so each device receives only the summed gradient for its own shard. ZeRO-3 also all-gathers each layer's parameters just before that layer's forward pass, frees them, and gathers them again for backward. Worked arithmetic with 200 GB of BF16 gradients on 8 devices: plain data parallelism moves 2 x 7/8 x 200 = 350 GB per device per step. ZeRO-3 moves 3 x 7/8 x 200 = 525 GB: two parameter all-gathers plus one gradient reduce-scatter, each (D-1)/D times the payload. ZeRO-3 buys its memory with about 1.5 times the traffic.

FSDP (fully sharded data parallel) is PyTorch's implementation of the ZeRO-3 pattern (*authored; S14 does not name it*). It wraps groups of layers as units, gathers a unit's parameters just in time, and frees them after use.

```mermaid
%% One ZeRO-3 or FSDP training step: each device keeps only its shard and gathers a layer just in time.
flowchart LR
    SH[("Local shard: 1/D of params, grads, optimizer")]:::store -->|"my parameter slice"| AG["All-gather one layer's parameters"]:::critical
    AG -->|"full layer weights"| FW["Forward on my sub-batch"]:::service
    FW -->|"free gathered weights"| AG2["All-gather again for backward"]:::queue
    AG2 -->|"full layer weights"| BW["Backward on my sub-batch"]:::service
    BW -->|"full local gradients"| RS["Reduce-scatter gradients"]:::queue
    RS -->|"summed gradient for my slice"| UP["Optimizer update on my slice"]:::service
    UP -->|"updated shard"| SH
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef queue    fill:#cffafe,stroke:#0891b2,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
```

The red step is the bottleneck. Every layer waits for its parameters to arrive unless the gather for the next layer overlaps with the current layer's compute.

## 13.7 Tensor, pipeline, and context parallelism

Data parallelism splits the batch. The next three methods split the model or the sequence.

**Tensor parallelism** splits the matrix multiplications inside a layer [S14 1:00:28 to 1:01:07]. Attention heads are independent, so each device computes the projections for its own heads, and the results are combined. The feed-forward block is split across its two matrices [S14 1:01:21 to 1:01:29]. *Authored precision:* the usual scheme splits the first matrix by columns, so each device computes a slice of the hidden units, and the second by rows, so each device produces a partial output. One all-reduce then sums the partial outputs. Worked arithmetic for a feed-forward block from width 8,192 to 32,768 and back, with tensor parallel size 8: each device holds an 8,192 by 4,096 slice of the first matrix and a 4,096 by 8,192 slice of the second, one eighth of the weights. That all-reduce happens inside every layer, so tensor parallelism is usually kept among devices with the fastest links. Tensor and data parallelism combine freely [S14 1:01:38 to 1:01:54].

**Pipeline parallelism** splits the layers into stages, one per device. S14 draws components 0 to 3 [S14 1:02:10 to 1:02:39]. A stage sends activations forward and keeps what its own backward pass needs. While a stage waits for its backward turn it is idle, and S14 calls that idle time the bubble. It leaves the fixes out of scope [S14 1:03:15 to 1:03:57]. *Authored supplement:* the standard fix splits the batch into m micro-batches that flow through the stages one after another. In the simple GPipe-style schedule with p stages, the idle fraction is (p - 1) / (m + p - 1). Worked arithmetic with S14's four stages:

| Micro-batches m | Bubble fraction 3 / (m + 3) |
|---|---|
| 1 | 75 percent |
| 4 | about 43 percent |
| 12 | 20 percent |
| 32 | about 8.6 percent |

More micro-batches shrink the bubble, but each in-flight micro-batch holds activations on every stage.

**Context parallelism** splits along the sequence. Each device keeps a group of queries and passes keys and values to its neighbor, so every query eventually meets every key [S14 1:04:12 to 1:06:05]. S14's example has two devices and two tokens. Each device first attends with its local key and value, then the devices swap keys and values and repeat.

S14 counts five dimensions of parallelism: data, tensor, pipeline, context, and expert. Section 13.8 covers the expert dimension. Nothing prevents mixing them. The costs are underused devices, GPUs rented at a price per hour, and communication [S14 1:08:09 to 1:09:21].

```mermaid
%% The five parallelism dimensions in S14: what each one splits and what it must communicate.
flowchart LR
    S["One training step"]:::client -->|"split the batch"| D["Data, with ZeRO sharding"]:::service
    S -->|"split matrices in a layer"| T["Tensor"]:::service
    S -->|"split the layers"| P["Pipeline"]:::service
    S -->|"split the sequence"| C["Context"]:::service
    S -->|"split the experts"| E["Expert"]:::service
    D -->|"gradient sync, parameter gathers"| N["Interconnect traffic"]:::critical
    T -->|"all-reduce inside every layer"| N
    P -->|"activations between stages, bubbles"| N
    C -->|"keys and values passed around"| N
    E -->|"tokens to and from expert devices"| N
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
```

*Worked memory-per-GPU example (authored arithmetic).* Take S14's 100-billion-parameter model with the 16-byte ledger, 1,600 GB of state. Use tensor parallel size 8 and pipeline parallel size 4, so 32 GPUs each hold 1/32 of every stored tensor. That is 1,600 / 32 = 50 GB of state per GPU, leaving 91 GB of a 141 GB device for activations and buffers. Now add data parallel size 2: two copies of that 32-GPU group, 64 GPUs in total. Per-GPU state stays at 50 GB, because data parallelism replicates. Adding ZeRO-1 across the two copies shards the 12 optimizer bytes, giving 2 + 2 + 12/2 = 10 bytes per parameter. That is 100 billion x 10 / 32 = 31.25 GB per GPU. The same 64 GPUs as ZeRO-3 in Section 13.6 hold more state per device, 31.25 GB against 25 GB. In exchange, the traffic moves from per-layer parameter gathers to activations and in-layer all-reduces.

## 13.8 Mixture of experts and expert parallelism

Scaling a dense layer is expensive. Doubling the width d of a d by d layer multiplies its weights and multiply-adds by 4, since (2d)^2 = 4d^2. A mixture-of-experts (MoE) layer replaces the single feed-forward block with m experts, each its own feed-forward network, and a router [S19 32:53 to 35:35]. S19 writes the routing step for a hidden vector h [S19 42:09 to 45:57]:

```
r = sigma(h W_r)                     one score per expert, sigma is a softmax or sigmoid
S = indices of the k largest r       the active experts
alpha_s = r_s / sum_{s' in S} r_s'   weights renormalized over the active set
output = sum_{s in S} alpha_s * E_s(h)
```

Worked arithmetic with m = 4 experts, scores r = (0.1, 0.4, 0.2, 0.3), and k = 2: S = {2, 4}, alpha_2 = 0.4 / 0.7, about 0.571, and alpha_4 = 0.3 / 0.7, about 0.429. Experts 1 and 3 do no work for this token. Because the weights sum to 1, the output keeps a similar scale [S19 45:40 to 45:57].

S19's sizes: k = 8 active experts out of m = 128 [S19 43:48], so 8 / 128 = 6.25 percent of experts run per token per layer (arithmetic). A name like "30B-A3B" means 30 billion total parameters with 3 billion active [S19 36:41 to 37:10], so 10 percent of parameters do compute per token (arithmetic). Routing is decided per token and per layer, not per sequence [S19 38:49 to 39:22]. Some designs, such as DeepSeek V3 in S19's account, add a shared expert that every token always uses [S19 46:08 to 46:34]. Training adds a regularizer that pushes routing toward uniform use. Otherwise a few experts take every token, the other experts waste memory, and the effective model is small [S19 47:09 to 48:00].

The trade is compute for memory. All 128 experts stay resident, so memory follows the total parameter count, while compute follows the active count [S19 50:13 to 50:22]. S19 argues that a dense 1-trillion-parameter model has almost no chance of being served, while 1 trillion parameters with about 30 billion active is "more like a 30B model" for compute [S19 50:24 to 51:06].

**Expert parallelism** places experts on different devices. After attention, each token is sent to the device that holds its chosen expert, processed, and sent back [S14 1:07:00 to 1:07:44]. *Authored note:* that is an all-to-all exchange in each direction for every MoE layer. Uneven routing leaves some devices idle, which is the systems reason for load balancing [S19 48:12 to 48:28].

## 13.9 The roofline model and arithmetic intensity

S14 defines three hardware quantities [S14 1:16:47 to 1:17:42]:

- Computational throughput, in FLOP/s (floating-point operations per second). It depends on the data type; lower-precision numbers allow more operations per second.
- Memory bandwidth: how fast data moves from HBM (high-bandwidth memory) to on-chip SRAM (static random-access memory), where the compute units read it.
- Arithmetic intensity: FLOPs performed per byte moved.

S14's orders of magnitude, with the warning "do not quote me on this without details": HBM about 100 GB, SRAM about 100 MB, bandwidth in terabytes per second, and compute in the thousands of teraFLOP/s [S14 1:18:53 to 1:19:20]. Earlier in the lecture, HBM moves "one or so terabyte per second" and SRAM "tens of terabyte per second" [S14 12:25 to 12:56].

Plot achievable FLOP/s against arithmetic intensity and you get a roof. A sloped part is limited by bandwidth. A flat part is limited by peak compute. The corner is the ridge point, where a kernel is neither memory-bound nor compute-bound [S14 1:20:36 to 1:21:31]. *Authored formula:*

```
attainable FLOP/s = min(peak FLOP/s, arithmetic_intensity * bandwidth)
ridge intensity   = peak FLOP/s / bandwidth
```

Worked arithmetic with round numbers at S14's orders of magnitude (not a datasheet): peak 1,000 teraFLOP/s and bandwidth 1 TB/s put the ridge at 1,000 FLOPs per byte.

Now take a matrix multiply of an m by k input with a k by n weight matrix, all values 2 bytes. It does 2mkn FLOPs and moves about 2(mk + kn + mn) bytes. With k = n = 8,192:

| Rows m | FLOPs | Bytes moved | Intensity | Regime against a 1,000 ridge |
|---|---|---|---|---|
| 1, one token | 134,217,728 | 134,250,496 | about 1 | memory-bound, about 0.1 percent of peak |
| 4,096, a prompt | 549,755,813,888 | 268,435,456 | 2,048 | compute-bound |

With one row, the weight matrix is read once to do one multiply-add per weight. With 4,096 rows, the same read is reused 4,096 times. This is the split S14 draws for inference [S14 1:21:42 to 1:22:20]. Decoding one token at a time loads all the weights for little compute, so it sits on the memory-bound slope. Prefill processes many positions at once and, if well implemented, sits in the compute-bound region. Chapter 18 builds its serving argument on this table.

```mermaid
%% Using the ridge point to decide which resource a kernel is short of, and what helps.
flowchart TD
    K["Kernel: FLOPs and bytes moved"]:::service -->|"divide"| AI["Arithmetic intensity"]:::service
    AI -->|"compare with peak over bandwidth"| Q{"Below the ridge point"}:::decision
    Q -->|"yes"| MB["Memory-bound: decode, small batches"]:::critical
    Q -->|"no"| CB["Compute-bound: prefill, large matmuls"]:::service
    MB -->|"remedy"| R1["Reuse each byte more: batch rows, fuse kernels, fewer bytes per value"]:::cache
    CB -->|"remedy"| R2["Cheaper math: lower-precision units, fewer FLOPs"]:::cache
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef cache    fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

## 13.10 FlashAttention: tiling to save memory traffic

Attention compares every query with every key, so for n tokens it forms an n by n score matrix. At 1,000 tokens that is 1,000 x 1,000 = 1 million entries, and sequences can reach tens of thousands of tokens [S14 10:39 to 11:09]. Worked arithmetic: at 32,768 tokens the matrix has 1,073,741,824 entries, 2 GiB at 2 bytes per entry, for one head in one layer.

A naive kernel makes three HBM round trips [S14 15:49 to 16:29]. It computes S = QK^T and writes S to HBM. It reads S, applies softmax, and writes the result back. It reads that result and multiplies by V. The cause is softmax: component i needs the sum over the whole row [S14 14:57 to 15:29].

FlashAttention rewrites one query row's output as a ratio of two running sums [S14 20:36 to 22:30]:

```
softmax(s) . v = (sum_i exp(s_i) v_i) / (sum_i exp(s_i))
```

Both sums can be built one key at a time. Large exponentials would overflow, so the kernel tracks the running maximum m and rescales the earlier partial sums whenever m grows [S14 27:17 to 38:41]:

```
m_t = max(m_{t-1}, s_t)
n_t = exp(m_{t-1} - m_t) * n_{t-1} + exp(s_t - m_t) * v_t
d_t = exp(m_{t-1} - m_t) * d_{t-1} + exp(s_t - m_t)
output = n_T / d_T
```

Multiplying numerator and denominator by the same constant leaves the ratio unchanged. That is why the rescaling is exact [S14 28:01 to 28:12].

Worked arithmetic with synthetic scores s = (1, 3, 2) and scalar values v = (10, 20, 30). Directly: e^1 x 10 + e^3 x 20 + e^2 x 30 = 650.57, over e^1 + e^3 + e^2 = 30.19, gives 21.547. Streaming:

| Step | m | Rescale factor | n | d |
|---|---|---|---|---|
| 1 | 1 | none | e^0 x 10 = 10 | 1 |
| 2 | 3 | e^(1-3) = 0.1353 | 1.353 + 20 = 21.353 | 0.1353 + 1 = 1.1353 |
| 3 | 3 | e^0 = 1 | 21.353 + e^(-1) x 30 = 32.390 | 1.1353 + 0.3679 = 1.5032 |

32.390 / 1.5032 = 21.547, the same answer without ever holding the whole row.

Tiling then moves small pieces of Q, K, and V into SRAM, updates (m, n, d) there, and writes only the output back. The n by n matrix is never materialized in HBM [S14 38:45 to 41:01]. S14 explains it one query vector at a time. *Authored note:* real kernels process blocks of queries against blocks of keys, sized to fit SRAM.

Backward needs the attention weights. FlashAttention recomputes them from Q, K, and the saved statistics instead of storing them. The slide S14 shows has 75.2 versus 66.6 GFLOPs, about 13 percent more arithmetic (75.2 / 66.6 = 1.129), "but the runtime here is much less" [S14 42:24 to 44:44]. The result is exact attention, not an approximation [S14 45:05 to 45:54]. FlashAttention saves memory traffic, not FLOPs. In roofline terms, it raises arithmetic intensity by cutting bytes moved. Versions 2, 3, and 4 retune the kernel for newer GPUs such as the Hopper series (H100, H200) and the Blackwell series (B100, B200) [S14 46:08 to 49:35]. This is the efficient attention kernel that Section 13.3 mentioned without derivation.

```mermaid
%% Naive attention writes the n by n matrix to HBM, while FlashAttention streams tiles through SRAM.
flowchart LR
    H[("HBM: Q, K, V")]:::store -->|"naive: read Q and K"| N1["Compute full S"]:::service
    N1 -->|"write n by n scores"| HS[("HBM: S and softmax of S")]:::critical
    HS -->|"read back twice"| N2["Softmax, then multiply by V"]:::service
    N2 -->|"write output"| O[("HBM: output")]:::store
    H -->|"flash: load one tile"| S[("SRAM tile")]:::cache
    S -->|"scores for this tile only"| F["Update running m, n, d"]:::service
    F -->|"next tile"| S
    F -->|"write output once"| O
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef cache    fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
```

## 13.11 Scaling laws and compute budgets

For many dense transformer training estimates, C approximately equals 6ND is a useful rough FLOP model, where N is parameter count and D is the number of training tokens. It assumes a particular accounting of forward and backward work and suppresses details such as sequence-dependent attention, embeddings, hardware utilization, and optimizer overhead.

A compute-optimal allocation balances model size and data for a specified family, training recipe, and objective. It is not a universal instruction to use one fixed tokens-per-parameter ratio. Inference cost and repeated deployment use can change the economically useful training choice. Mixture-of-experts models further separate total parameters from the active parameter path for a token, while routing and communication add costs (Section 13.8).

The next chapter adapts a pretrained checkpoint to instructions. The trade-off of efficiency methods is that the system becomes less transparent. Keep a simple baseline and an explicit resource ledger so a smaller allocation or shorter timer does not conceal changed training semantics or degraded quality.

## 13.12 Exercises

Work through [Practical 07: Precision and training memory](../practicals/07-precision-and-training-memory.md) at the checkpoint specified there. These are authored exercises; their empirical outcomes are not reference lecture results.

1. Why is a checkpoint file size insufficient to estimate training memory?
2. Which resource does activation checkpointing save, and what does it spend?
3. Which assumptions make a FLOP estimate different from a wall-time claim?
4. A synthetic 40-billion-parameter model uses the 16-byte ledger of Section 13.5 on 16 devices. Compute per-device state for plain data parallelism and for ZeRO stages 1, 2, and 3. Which stage first fits under 141 GB, and what extra communication does it add?
5. A pipeline has 8 stages. Under the (p - 1) / (m + p - 1) model, how many micro-batches keep the bubble below 10 percent? What memory cost grows as m grows?
6. Compute the arithmetic intensity of an 8,192 by 8,192 two-byte weight matrix applied to 64 rows at once. Is it above or below a 1,000 FLOPs per byte ridge? What does that imply for batching decode requests?
7. Redo the online softmax of Section 13.10 for s = (2, 0, 4) and v = (1, 2, 3), and check it against the direct formula. Then explain why FlashAttention can do more FLOPs yet finish sooner.

## 13.13 Further reading

Read the assigned sections of **S14, S19, S09, S02, S04** in [the source map](../sources.md#chapter-reading-map).

---

[Previous chapter](12-evaluating-models-and-experiments.md) | [Contents](../curriculum.md) | [Next chapter](14-instruction-tuning-and-chat.md)
