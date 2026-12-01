# Course glossary

Definitions follow the course's conventions. The linked chapter supplies the mechanism, worked example, and limits.

| Term | Meaning | Chapter |
|---|---|---|
| Activation | An intermediate tensor calculated for a particular input, layer, and position. | [04](chapters/04-embeddings-and-representations.md) |
| Adapter | A compatible trainable addition to a base model, often saved separately from frozen base weights. | [15](chapters/15-low-rank-adaptation.md) |
| Advantage | Reward-to-go minus a state baseline; positive when an action did better than expected from that state. | [16](chapters/16-preferences-rewards-and-reasoning.md) |
| Arithmetic intensity | FLOPs performed per byte moved from memory; compared with the ridge point to tell memory-bound from compute-bound work. | [13](chapters/13-efficient-training-and-scaling.md) |
| Attention | An input-dependent weighted mixture of value vectors, with weights derived from query/key scores. | [06](chapters/06-attention-from-first-principles.md) |
| Autoregressive | Factorizing a sequence into next-item predictions conditioned on previous items. | [01](chapters/01-what-a-language-model-learns.md) |
| Baseline (RL) | A state-dependent quantity subtracted from the return in a policy gradient; it keeps the estimate unbiased and can cut its variance. | [16](chapters/16-preferences-rewards-and-reasoning.md) |
| Batch | Examples processed together; its axis is distinct from token positions and features. | [02](chapters/02-tensors-probability-and-gradients.md) |
| BF16 | A 16-bit floating-point format with an FP32-like exponent range and fewer significand bits. | [13](chapters/13-efficient-training-and-scaling.md) |
| BPE | Byte-pair encoding: an ordered learned merge procedure for adjacent symbols. | [03](chapters/03-text-bytes-and-tokenization.md) |
| Bradley-Terry model | A pairwise model where P(i beats j) is a sigmoid of the strength difference; fitted jointly to arena votes or preference pairs. | [12](chapters/12-evaluating-models-and-experiments.md) |
| Causal mask | A visibility rule that excludes future keys from a next-token position. | [07](chapters/07-causality-heads-and-position.md) |
| Chat template | Checkpoint-compatible serialization of messages, roles, boundaries, and output prefix. | [14](chapters/14-instruction-tuning-and-chat.md) |
| Checkpoint | Model weights plus configuration and, for resume, optimizer/data/random state. | [11](chapters/11-training-a-small-language-model.md) |
| Cohen's kappa | Agreement between two raters after removing the agreement expected by chance: (p_o - p_e) / (1 - p_e). | [12](chapters/12-evaluating-models-and-experiments.md) |
| Contamination | Benchmark items or their answers appearing in a model's training data, which inflates the score. | [12](chapters/12-evaluating-models-and-experiments.md) |
| Context | The supplied token prefix available to a request, within the model/runtime limits. | [01](chapters/01-what-a-language-model-learns.md) |
| Context compaction | Shrinking an agent's context near its limit by deleting stale tool outputs, sliding a window, or summarizing into buckets. | [19](chapters/19-retrieval-tools-and-compound-systems.md) |
| Continuous batching | Iteration-level scheduling that admits and retires sequences after every decode step instead of waiting for a fixed batch. | [18](chapters/18-kv-caches-and-serving.md) |
| Contrastive learning | Training embeddings by pulling positive pairs together and pushing other items apart, often with a softmax cross-entropy over a batch. | [19](chapters/19-retrieval-tools-and-compound-systems.md) |
| Cross-entropy | For an observed target, the negative log probability assigned to it. | [05](chapters/05-next-token-prediction-and-loss.md) |
| Data parallelism | Splitting the batch across devices that each run the full model, then synchronizing gradients. | [13](chapters/13-efficient-training-and-scaling.md) |
| Decode | Select continuation tokens from model logits under a chosen policy. | [09](chapters/09-generating-text.md) |
| DPO | Direct preference optimization: a reference-relative pairwise response objective. | [16](chapters/16-preferences-rewards-and-reasoning.md) |
| Elo rating | An online pairwise rating updated by K times (actual minus expected score), on a base-10, 400-point scale. | [12](chapters/12-evaluating-models-and-experiments.md) |
| Embedding | A trainable vector indexed by a discrete id; not the same object as every contextual hidden state. | [04](chapters/04-embeddings-and-representations.md) |
| Evaluation split | Examples withheld under an explicit sampling/boundary protocol for assessing a defined claim. | [10](chapters/10-building-the-pretraining-dataset.md) |
| Fine-tuning | Optimization of selected model parameters on additional examples or objectives. | [14](chapters/14-instruction-tuning-and-chat.md) |
| FlashAttention | An exact attention kernel that tiles queries, keys, and values through on-chip memory with an online softmax, never storing the full score matrix. | [13](chapters/13-efficient-training-and-scaling.md) |
| FLOP | A floating-point operation; estimated FLOPs are not measured wall time. | [13](chapters/13-efficient-training-and-scaling.md) |
| FSDP | Fully sharded data parallel: PyTorch's implementation of ZeRO-3-style sharding of parameters, gradients, and optimizer state. | [13](chapters/13-efficient-training-and-scaling.md) |
| Gradient | Local derivative of a scalar objective with respect to a parameter tensor. | [02](chapters/02-tensors-probability-and-gradients.md) |
| Grouped-query attention | An attention architecture with fewer key/value heads shared among more query heads. | [18](chapters/18-kv-caches-and-serving.md) |
| GRPO | Group relative policy optimization: policy training using relative reward information within response groups. | [16](chapters/16-preferences-rewards-and-reasoning.md) |
| Harness | Everything around an agent's model: tools, prompts, action ordering, permissions, memory, and compaction. | [19](chapters/19-retrieval-tools-and-compound-systems.md) |
| Hidden state | A contextual activation vector at one layer and position. | [04](chapters/04-embeddings-and-representations.md) |
| Inference | Use of model weights to calculate outputs, normally without weight updates. | [01](chapters/01-what-a-language-model-learns.md) |
| KV cache | Saved per-layer keys and values for the same causal prefix during incremental inference. | [18](chapters/18-kv-caches-and-serving.md) |
| LayerNorm | Per-position normalization over feature coordinates, with learned affine parameters. | [08](chapters/08-the-decoder-transformer.md) |
| LLM-as-a-judge | Using a language model with a rubric to grade outputs; an instrument that must be calibrated against human labels. | [12](chapters/12-evaluating-models-and-experiments.md) |
| Logit | An unrestricted vocabulary score before softmax. | [05](chapters/05-next-token-prediction-and-loss.md) |
| LoRA | Low-rank adaptation: a frozen base matrix plus a trainable factorized additive update. | [15](chapters/15-low-rank-adaptation.md) |
| Loss mask | A choice of target positions that contribute to the optimization objective. | [05](chapters/05-next-token-prediction-and-loss.md) |
| MCP | Model Context Protocol: a standard by which applications connect to servers that expose tools, prompts, and resources. | [19](chapters/19-retrieval-tools-and-compound-systems.md) |
| MDP | Markov decision process: states, actions, transition probabilities, reward, and discount. | [16](chapters/16-preferences-rewards-and-reasoning.md) |
| Mixture of experts | A layer with many expert networks and a router that sends each token to a few of them, so active parameters are a fraction of the total. | [13](chapters/13-efficient-training-and-scaling.md) |
| MLP | A multilayer perceptron; a decoder feed-forward sublayer transforms features per position. | [08](chapters/08-the-decoder-transformer.md) |
| Multi-query attention | Grouped-query attention with a single key/value head shared by every query head. | [18](chapters/18-kv-caches-and-serving.md) |
| NF4 | A non-uniform four-bit weight format associated with a roughly normal weight-distribution assumption. | [17](chapters/17-quantization-and-qlora.md) |
| Paged attention | Allocating the KV cache in fixed-size blocks mapped through a per-request block table, to avoid reserving maximum-length regions. | [18](chapters/18-kv-caches-and-serving.md) |
| pass@k | The probability that at least one of k attempts passes a checker; estimated as 1 - C(n-c, k) / C(n, k) from n samples with c successes. | [12](chapters/12-evaluating-models-and-experiments.md) |
| Perplexity | The exponential of mean natural-log negative likelihood per defined token unit. | [12](chapters/12-evaluating-models-and-experiments.md) |
| Pipeline parallelism | Splitting a model's layers into stages on different devices, with micro-batches to shrink idle bubbles. | [13](chapters/13-efficient-training-and-scaling.md) |
| Policy gradient | The gradient of expected return, estimated as the expectation of grad log pi times a return or advantage. | [16](chapters/16-preferences-rewards-and-reasoning.md) |
| PPO | Proximal policy optimization: a policy-gradient family using constraints such as clipped probability ratios. | [16](chapters/16-preferences-rewards-and-reasoning.md) |
| Prefill | Processing prompt positions before incremental output decoding. | [18](chapters/18-kv-caches-and-serving.md) |
| Pretraining | Broad corpus optimization that produces base-model parameters, commonly using next-token learning. | [11](chapters/11-training-a-small-language-model.md) |
| QLoRA | Low-rank adaptation with a frozen quantized base and a compatible reconstruction/compute training path. | [17](chapters/17-quantization-and-qlora.md) |
| Quantization | Mapping values to finite codes and reconstruction metadata. | [17](chapters/17-quantization-and-qlora.md) |
| RAG | Retrieval-augmented generation: insert selected external evidence into model context. | [19](chapters/19-retrieval-tools-and-compound-systems.md) |
| ReAct | Reason plus act: an agent loop that observes, plans, calls a tool, and observes the result until done. | [19](chapters/19-retrieval-tools-and-compound-systems.md) |
| Residual connection | An identity path added to a learned sublayer update. | [08](chapters/08-the-decoder-transformer.md) |
| Reward-to-go | The discounted sum of rewards from the current step onward; earlier rewards drop out of the policy gradient. | [16](chapters/16-preferences-rewards-and-reasoning.md) |
| Roofline model | Attainable FLOP/s as the minimum of peak compute and arithmetic intensity times memory bandwidth. | [13](chapters/13-efficient-training-and-scaling.md) |
| RoPE | Rotary position embeddings: position-dependent coordinate rotations of queries and keys. | [07](chapters/07-causality-heads-and-position.md) |
| SFT | Supervised fine-tuning on desired outputs under a defined serialization and loss mask. | [14](chapters/14-instruction-tuning-and-chat.md) |
| Skill | A stored recipe for a repeated agent workflow: prompting, optional scripts, and related files, loaded when needed. | [19](chapters/19-retrieval-tools-and-compound-systems.md) |
| Softmax | Normalization of real scores into a categorical distribution by exponentiation and division by their sum. | [05](chapters/05-next-token-prediction-and-loss.md) |
| Speculative decoding | A draft model proposes tokens that the target verifies in one pass, with an acceptance rule that preserves the target distribution. | [18](chapters/18-kv-caches-and-serving.md) |
| Sub-agent | An agent started by another agent with its own context and loop, returning only a short report. | [19](chapters/19-retrieval-tools-and-compound-systems.md) |
| Temperature | A positive scaling divisor on logits used in a sampling policy. | [09](chapters/09-generating-text.md) |
| Tensor parallelism | Splitting the matrix multiplications inside a layer across devices, with a collective to combine partial results. | [13](chapters/13-efficient-training-and-scaling.md) |
| Token | A vocabulary item represented by an integer id; it need not be a whole word or character. | [03](chapters/03-text-bytes-and-tokenization.md) |
| Tool call | A structured proposal from the model naming a tool and arguments; the harness validates and executes it, then returns the result. | [19](chapters/19-retrieval-tools-and-compound-systems.md) |
| TTFT and TPOT | Time to first token, covering queueing and prefill, and time per output token during decode. | [18](chapters/18-kv-caches-and-serving.md) |
| Verifiable reward | A reward computed by a program, such as matching a parsed answer against ground truth, instead of a learned judge. | [16](chapters/16-preferences-rewards-and-reasoning.md) |
| Weight tying | Reusing a parameter table, such as input embeddings, for the output projection. | [04](chapters/04-embeddings-and-representations.md) |
| ZeRO | Zero Redundancy Optimizer: sharding optimizer state (stage 1), gradients (stage 2), and parameters (stage 3) across data-parallel devices. | [13](chapters/13-efficient-training-and-scaling.md) |
