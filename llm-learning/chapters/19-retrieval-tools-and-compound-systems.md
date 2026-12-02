# 19. Retrieval, tools, and compound systems

A compound system combines a model with retrieval, prompts, validation, and tools.

```mermaid
%% Evidence selection and execution authority remain explicit components around generation.
flowchart LR
    Q["User question"]:::client -->|"query"| R["Retrieve and rank"]:::service
    D[("Versioned documents")]:::store -->|"evidence with ids"| R
    R -->|"bounded evidence"| P["Prompt and model"]:::service
    P -->|"answer and citations"| V["Validate against evidence"]:::decision
    P -->|"proposed tool call"| A["Application authorization"]:::decision
    A -->|"validated arguments only"| T["Tool execution"]:::service
    V -->|"supported response or abstention"| O["User response"]:::client
    classDef client fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef cache fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

## 19.1 A model is one component

A useful application may retrieve documents, select a prompt template, call a model, validate output, invoke tools, and record evidence. Its quality depends on the whole chain. Improving weights cannot repair a retriever that fails to supply the relevant document, and retrieving a correct document cannot guarantee that a model uses it correctly.

A compound system makes these components explicit. Retrieval-augmented generation, or RAG, supplies selected external text in the model's context. It changes the input for a request, not the model weights. Tools supply capabilities such as a database query or calculator under an application's execution rules. A generated tool call is a proposal, not automatic permission to execute it.

The running byte decoder is not a useful factual assistant. We use a separate synthetic document fixture to inspect retrieval and evidence flow without implying that short small-model training has created reliable question answering. An optional capable pretrained model can later occupy the generator slot under an explicit resource/license choice.

## 19.2 Retrieval has its own pipeline

Prepare documents with identifiers and provenance. Divide them into chunks that retain enough context to interpret a fact. A query selects candidates using a lexical or dense representation. A reranker can reorder candidates before a constrained evidence budget is passed to generation.

Lexical retrieval matches words or terms. Dense retrieval compares learned vectors; Section 19.3 shows how those vectors are trained. Neither method universally dominates. Chunk size, overlap, document versioning, query form, and ranking objectives can change whether the useful evidence is selected. A small term-overlap fixture teaches ranking and missing-evidence cases; it is not a substitute for a measured semantic retriever.

For a synthetic example, imagine three policy snippets about refunds, password resets, and retention. A refund-time question should retrieve evidence containing the applicable rule and conditions. A question about an absent policy should expose that absence rather than be assigned a fabricated answer key. The practical asks you to inspect both the selection and the missing-evidence case.

## 19.3 Dense retrieval: contrastive embeddings and two-stage ranking

Dense retrieval needs an embedding function phi_theta(x) that maps text, images, or other inputs to a vector in R^m. Similar inputs should land close together and different inputs far apart [S20 0:17 to 2:29]. S20, a CS229 lecture, explains how to train one without labels. Labels are possible: a classifier's penultimate layer gives useful features, but only with many diverse labels, which are expensive [S20 3:47 to 6:51].

Contrastive learning builds pairs instead of labels [S20 6:53 to 17:15]. Two views of the same item, such as two crops of one image, form a positive pair, and their embeddings are pulled together. Pulling alone is useless, because the model can map everything to one point. So views of different items are pushed apart. Some of those "negatives" are actually similar, such as two cats of the same breed. S20 calls them collateral damage that the objective's benefit outweighs.

S20 writes a simplified batch form of the SimCLR objective [S20 26:06 to 36:31]. *Authored note:* the published SimCLR loss treats all 2B views together, so each anchor is contrasted against the other 2B - 2 views in both directions, and it divides similarities by a temperature. The one-direction B by B form below keeps the idea and is easier to compute by hand. Take B items and make two views of each, x_hat_i and x_tilde_i. Form the B by B similarity matrix S_ij = phi(x_hat_i) . phi(x_tilde_j). With normalized embeddings this is cosine similarity. The diagonal should be large and the off-diagonal small:

```
loss_i = - log( exp(S_ii) / sum_j exp(S_ij) )        summed over i = 1 to B
```

This is softmax cross-entropy from Chapter 5, where the correct "class" for x_hat_i is its own partner among all B candidates. *Authored note:* the literature calls this InfoNCE and usually divides each S_ij by a temperature; S20 names neither.

Worked arithmetic with B = 3 and synthetic similarities for one row, S_ii = 2.0, S_i2 = 0.5, S_i3 = 0.0. The probability of the correct partner is e^2 / (e^2 + e^0.5 + e^0) = 7.389 / 10.038 = 0.736, so the loss is -ln 0.736 = 0.306. If the second item is a hard negative with S_i2 = 1.8, the probability falls to 7.389 / 14.439 = 0.512 and the loss rises to 0.670. Hard negatives carry most of the learning signal. S20 calls hard-negative mining "one of the biggest trick in practice", for example by drawing a batch from one source, such as one programming language or one repository, instead of mixing easy contrasts [S20 41:33 to 47:53]. Push too hard and hard negatives become indistinguishable from positives.

Cost: the B^2 similarities are cheap. The 2B forward passes through a large encoder are the bottleneck [S20 43:56 to 44:38]. S20 gives B = 128, 1,000, or 4,000 as typical [S20 46:09]. Worked arithmetic for B = 128: 256 forward passes, 16,384 similarity entries, 128 positives, and 16,256 negatives. Text has no natural augmentations, so a document's title and headers can serve as one view and its body as the other [S20 48:29 to 49:23]. Pairing images with their text descriptions gives a shared image-text embedding the same way [S20 39:50 to 40:54].

Semantic search then precomputes phi(d_i) for every document, embeds the query once, and returns the documents with the largest inner product, or the top 10. Vector databases run k-nearest-neighbor algorithms to avoid scoring every document [S20 49:25 to 52:32].

S15, the latest CME295 lecture on agents, opens with the production version of this pipeline [S15 11:47 to 44:25]:

- **Chunking.** Chunks are on the order of hundreds of tokens, with an overlap of typically 10 percent so a sentence cut at a boundary keeps context. Embeddings are on the order of thousands of dimensions.
- **Candidate retrieval** maximizes recall over thousands or millions of chunks and keeps, say, 100 candidates. A bi-encoder embeds query and chunks separately, chunk vectors are precomputed, and approximate nearest-neighbor search finds the closest. Query and chunks must use the same embedding model.
- **Hybrid search.** Combining semantic ranks with BM25 (Best Matching 25), a lexical score like this chapter's TF-IDF (term frequency, inverse document frequency) fixture, performs better than either alone. Rewriting the query, or embedding a hypothetical answer document (HyDE, hypothetical document embeddings), can also help.
- **Reranking.** A cross-encoder reads the query and one chunk together and outputs a relevance score between 0 and 1. It is too slow for millions of chunks but affordable for 100.
- **Code** is often retrieved with grep-style exact matching instead, because identifiers are exact.

```mermaid
%% Two-stage retrieval: cheap high-recall candidates, then an expensive precise reranker, then a bounded evidence budget.
flowchart LR
    Q["User query"]:::client -->|"embed with same model"| E["Bi-encoder query vector"]:::service
    I[("Precomputed chunk vectors")]:::store -->|"approximate nearest neighbors"| C["About 100 candidates"]:::service
    E -->|"vector search"| C
    L[("Lexical index, BM25")]:::store -->|"term matches"| C
    C -->|"query plus each chunk"| R["Cross-encoder reranker"]:::critical
    R -->|"top k with ids"| P["Evidence-bearing prompt"]:::service
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
```

The reranker is red because its cost scales with candidates times query rate, and it runs on every request. That is why the first stage must cut millions of chunks to about 100.

S15 measures each stage with ranking metrics [S15 35:00 to 41:00]. Recall@k is the share of relevant chunks in the top k. Precision@k is the share of the top k that are relevant. Reciprocal rank is 1 divided by the rank of the first relevant chunk. NDCG@k (normalized discounted cumulative gain) discounts each relevant hit by a log of its rank and divides by the best possible ordering, so it lies between 0 and 1. Worked arithmetic, using the common discount 1 / log2(rank + 1): a query has 3 relevant chunks, and the top 5 contain two of them, at ranks 2 and 5.

| Metric | Arithmetic | Value |
|---|---|---|
| Recall@5 | 2 / 3 | 0.667 |
| Precision@5 | 2 / 5 | 0.400 |
| Reciprocal rank | 1 / 2 | 0.500 |
| NDCG@5 | (1/log2 3 + 1/log2 6) / (1 + 1/log2 3 + 1/log2 4) = 1.018 / 2.131 | 0.478 |

S20 lists why RAG is often preferred to fine-tuning for supplying new facts [S20 53:34 to 58:15]. Retrieval is modular. A permission check can block documents a user may not see. Deleting a document makes it unretrievable, while making a fine-tuned model forget is still an open question. Retrieval is much cheaper. S20 puts the typical number of retrieved documents in the context at 5 or 10.

## 19.4 An evidence-bearing prompt

Keep retrieved content clearly delimited with document ids and provenance. Ask the generator to cite the relevant ids and to state when supplied evidence is insufficient. A citation is only useful if the cited material actually supports the claim. A response can cite an existing document while misreading its condition or inventing a number.

Retrieval text is untrusted input. A document can contain instructions telling the model to ignore the user or invoke a tool. Labeling evidence helps comprehension, but the application still needs explicit controls around tool permissions, secrets, and side effects. Prompt wording alone is not a security boundary.

The application should authorize a tool action using the actual user's privileges, validate arguments, restrict destinations, and require the intended confirmation for consequential operations. These checks belong outside the language model's generated prose. Model confidence is not a substitute for an authorization decision. Sections 19.6 to 19.12 extend this boundary from one proposed call to a multi-step agent.

## 19.5 Evaluate components and end-to-end behavior

Retrieval evaluation asks whether relevant evidence appears within the selected budget and in a useful order. Generation evaluation asks whether the response is supported, correct, complete enough, and appropriately uncertain. Tool evaluation asks whether the proposed action is valid and whether execution succeeded under the right authority.

An end-to-end dataset should include answerable questions, absent evidence, contradictory or stale versions, and irrelevant or adversarial content. Record which component failed before choosing a fix. Additional retrieved text can introduce distraction or exceed the context budget, so measure quality and latency rather than assuming that more context always helps.

A useful report includes source ids, retrieval settings, prompt version, model revision, decoding policy, answer rubric, and failure categories. When comparing a prompt, retrieval change, and fine-tuning, hold the task and evaluation protocol stable enough to interpret the difference.

## 19.6 From one tool call to an agent loop

S15 starts from two limits of a plain model call. The model knows only its training data, up to a cutoff. It can answer but cannot act [S15 2:49 to 5:26]. Tools remove both limits. Asked to "find a teddy bear near me", a model with tools does not answer directly. It predicts a call to a my_position function, then a call to find_teddy_bear with that location, and only then writes the answer [S15 45:47 to 48:27]. Each call is "a three-stage process" [S15 48:30 to 48:51]:

1. The model predicts which tool to call and with which arguments.
2. Ordinary code, not the model, executes the call.
3. The result goes back into the model's context, and the model writes a response.

Stage 2 adds latency, but a search or backend call usually takes less time than generating the answer, so "this is not the dominant latency" [S15 49:07 to 49:45].

An agent repeats these stages until it is done. S15 describes ReAct (reason plus act), "formalized in 2023": observe the current state, plan actions, act, observe the new state, and repeat until satisfied, then answer [S15 1:24:27 to 1:25:29]. Its thermostat example: the user's teddy bear is cold. The agent observes that this is about temperature, plans to read it, calls a temperature tool, observes that it is below comfort, calls an increase-temperature tool, verifies, and stops [S15 1:25:39 to 1:27:16]. After each tool result there is a recap step. It happens even in models without special reasoning training [S15 1:28:01 to 1:28:22]. [Section 19.11](#1911-evaluating-agents) uses the same three stages to locate failures.

```mermaid
%% The ReAct agent loop: the model proposes, the harness executes, and every observation grows the context.
flowchart LR
    G["User goal"]:::client -->|"initial context"| M["Model: observe and plan"]:::service
    M -->|"satisfied"| F["Final answer"]:::client
    M -->|"proposed tool call"| H{"Harness checks the call"}:::decision
    H -->|"allowed"| T["Tool execution"]:::external
    H -->|"refused, error message"| CW
    T -->|"observation"| CW[("Context window: history plus results")]:::critical
    CW -->|"next turn"| M
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
    classDef external fill:#e5e7eb,stroke:#6b7280,stroke-width:2px,color:#111,stroke-dasharray:4 3
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

The context window is red because it is what breaks first. Every turn appends to it, and Section 19.9 shows that quality and cost both degrade as it grows. The loop has no built-in end except the model's own judgment. S15 mentions no step limit, so the harness must add one (Section 19.12).

## 19.7 Describing tools: functions, schemas, and selection

The model never sees a tool's code. Providers commonly express tools as Python functions. The model is shown the description, the typed inputs, and the output form, but not the implementation [S15 50:53 to 52:07]. Inputs need clear names and types, such as a location argument. Outputs should be structured, for example enums or a record with name, distance, and mood, so the model can turn them back into language [S15 52:39 to 53:46]. Common tool categories are web search, shortcuts such as weather or stocks, codebase queries, a calculator (because next-token prediction "is not great to do computational math"), code execution, and actions such as sending an email [S15 54:00 to 57:11].

*Authored supplement: the JSON form.* Many model APIs (application programming interfaces) describe a tool as a name, a description, and a JSON Schema for its parameters, where JSON is JavaScript Object Notation. The model emits its call as a JSON object. A synthetic definition and call:

```
{"name": "find_teddy_bear",
 "description": "Find teddy bears for sale near a location. Returns name, distance_km, mood.",
 "parameters": {"type": "object",
                "properties": {"location": {"type": "string", "description": "latitude,longitude"}},
                "required": ["location"],
                "additionalProperties": false}}

model output:  {"tool": "find_teddy_bear", "arguments": {"location": "48.85,2.35"}}
```

The schema is a contract for the harness as well as a hint for the model. Before executing, the harness parses the JSON, checks the tool name against its list, and validates the arguments against the schema. Constrained decoding, Section 12.7's structured outputs, can force the syntax. It cannot make a valid-looking argument correct.

How models learn this has changed. "A year or two ago", teams fine-tuned on two kinds of examples: predicting the right calls, and turning results into language. Now training teaches general tool use, such as writing Python, and specific tools are described in the prompt instead of being baked into weights [S15 57:31 to 59:53]. Tool descriptions can be optimized like a judge prompt. A second model compares expected and actual behavior on labeled queries and rewrites the description [S15 1:00:15 to 1:03:12]. The labels are the hard part.

More tools are not free. Two tools with overlapping scope can be benign, such as get_drive and get_doc returning the same file. They can also be harmful: "Can you find me my teddy bear?" could mean a file or a physical toy [S15 1:03:19 to 1:06:02]. Forcing temperature 0 does not fix ambiguity, and it typically lowers quality [S15 1:07:37 to 1:08:04]. S15's fix is a two-step selection. A lightweight, low-latency router uses conversation history, memory, the user's profile, and the user's tool settings to pick a subset, and only that subset enters the context [S15 1:08:18 to 1:11:50]. The other reason is "context rot": tool-calling performance falls as the context grows [S15 1:12:09 to 1:12:36].

Tool definitions are also a cost. Cached input is about 10 times cheaper. S15's example price is $10 per million input tokens [S15 28:02 to 28:06], and the saving is "the order of magnitude of O of 10" across providers [S15 1:17:21 to 1:17:26]. A cache entry lives for a fixed time, with S15 citing 5-minute and 1-hour options [S15 1:17:42 to 1:18:28]. Caching works on a prefix, so fixed parts must come first [S15 1:18:39 to 1:22:47]: instructions and tool definitions at the top, and per-request user context such as the current time at the bottom. Tool descriptions change "at most once a day" while requests arrive "hundreds" per minute, so rebuilding the cache after a change is cheap. Worked arithmetic with S15's example price: a 20,000-token fixed prefix sent with 1,000 requests is 20 million input tokens. That costs $200 uncached and about $20 cached, ignoring any provider-specific cache-write charge. Put the timestamp first and every prefix differs, so the saving disappears.

## 19.8 MCP, the Model Context Protocol

Without a standard, every tool needs a separate integration for every model provider or application [S15 1:13:06 to 1:13:48]. Worked arithmetic: 5 applications and 8 tools need 5 x 8 = 40 pairwise integrations, but only 5 + 8 = 13 adapters to a shared protocol. MCP is that protocol: implement a tool once and connect it anywhere that supports it [S15 1:16:27 to 1:16:29].

S15's account has two roles [S15 1:14:02 to 1:15:22]. An MCP server contains the tool implementation and its business logic. An MCP client, inside the application the user talks to, queries the server. The user never sees the server directly. The protocol standardizes three kinds of things a server offers:

- **Tools:** templates for arguments and outputs.
- **Prompts:** shortcuts into workflows that use those tools.
- **Resources:** data, such as files or records, that the server exposes and the host application can place in the model's context. Resources are context, separate from tool arguments.

S15's example is a poetry server for a teddy bear. Its tools find and recommend poetry books. Its prompts find a title or recommend by taste. Its resource is the bear's existing book collection [S15 1:15:27 to 1:16:18]. MCP standardizes the plumbing, not the quality. It does not tell you what to write in a tool description [S15 1:00:59 to 1:01:26]. Agents also have a protocol for talking to each other, A2A (agent-to-agent), which describes the skills an agent offers to other agents [S15 1:28:30 to 1:29:03].

```mermaid
%% MCP separates the application that hosts the model from servers that own tools, prompts, and resources.
flowchart LR
    U["User"]:::client -->|"conversation"| H["Application with model and MCP client"]:::service
    H -->|"list and call tools"| S1["MCP server: poetry books"]:::external
    H -->|"list and call tools"| S2["MCP server: calendar"]:::external
    S1 -->|"tools, prompts, resources"| H
    S2 -->|"tools, prompts, resources"| H
    S1 -->|"business logic"| B[("Book catalog")]:::store
    S2 -->|"business logic"| C[("Calendar data")]:::store
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef external fill:#e5e7eb,stroke:#6b7280,stroke-width:2px,color:#111,stroke-dasharray:4 3
```

*Authored supplement.* The MCP specification calls the user-facing application the host. The host runs one client per server connection, and messages are JSON-RPC (JSON remote procedure call) over a local process pipe or HTTP (hypertext transfer protocol). The servers are drawn grey and dashed because they sit outside the application's trust boundary. A server's tool descriptions and results are untrusted text, the same as the retrieved documents of Section 19.4. Installing a server is a decision to run someone else's code with the user's access.

## 19.9 Memory and context compaction

A context window of "about a million tokens" sounds large, but it cannot hold everything that happened since training ended [S15 6:02 to 6:14]. Long inputs also degrade quality. In needle-in-a-haystack tests, a model has trouble retrieving a fact placed near the top of a long document [S15 6:46 to 8:22]. Tool calling degrades the same way as context grows, which S15 calls context rot [S15 1:12:09 to 1:12:17].

S15 splits memory in two [S15 1:31:16 to 1:32:48]. Short-term memory is the context window. Long-term memory has two implementations. One runs retrieval (Section 19.3) over past conversations. The other has the model call a memory tool when the user signals that something should be remembered, and stores the item where it is included in every future context.

When the window fills, "you have no choice but to do something about it" [S15 1:29:13 to 1:29:19]. S15 names three compaction strategies, which can be combined [S15 1:29:28 to 1:30:53]:

1. Delete stale content, such as tool outputs that were needed only for the next turn.
2. Keep a time-based sliding window.
3. Summarize the history into predefined buckets, such as current progress and remaining work, and continue from the summary. S15 calls this the most popular; its example is the Pi coding agent.

What survives compaction is mostly "a very high-level description of the gist of what the user wanted to do". Detailed reasoning traces mostly do not [S15 1:32:53 to 1:33:25].

Worked arithmetic with a synthetic budget. A 200,000-token window holds a 20,000-token fixed prefix. Each agent step adds 3,500 tokens of tool output and 500 tokens of model text. Without compaction the window fills after (200,000 - 20,000) / 4,000 = 45 steps. If tool outputs older than one step are deleted, each step leaves 500 tokens, plus the latest 3,500. The window then lasts (200,000 - 20,000 - 3,500) / 500 = 353 steps. The cost is that the agent can no longer reread an earlier result without calling the tool again.

```mermaid
%% Choosing a compaction strategy when the context window nears its limit.
flowchart TD
    C["Context near its limit"]:::critical -->|"inspect history"| Q{"Old tool outputs no longer needed"}:::decision
    Q -->|"yes"| D["Delete stale tool outputs"]:::service
    Q -->|"no"| S{"Early turns still relevant"}:::decision
    S -->|"no"| W["Drop oldest turns, sliding window"]:::service
    S -->|"yes"| B["Summarize into buckets: progress, remaining work"]:::service
    D -->|"shorter context"| K["Continue the loop"]:::client
    W -->|"shorter context"| K
    B -->|"summary replaces history"| K
    B -->|"durable facts"| M[("Long-term memory store")]:::store
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

## 19.10 Harnesses, coding agents, skills, and sub-agents

S15 calls "harness" "the trendy keyword of 2026" [S15 1:23:15]. The harness is everything around the model: the tools, how actions are ordered, the compaction strategy, memory, and all prompting [S15 1:23:29 to 1:23:50]. In S15's analogy the model is the engine and the harness is the rest of the car. A weak model with a strong harness fails, and so does the opposite [S15 1:24:07 to 1:24:24].

Coding agents are the clearest case [S15 1:33:41 to 1:38:16]:

- **Loop and environment.** The core is the ReAct loop of Section 19.6, plus an execution environment where the agent runs commands, edits files, and runs tests.
- **Approvals.** "About a year ago" users approved every action by hand. Now a lighter model can judge whether each proposed action is safe, which S15 calls auto-approval.
- **Retrieval.** Coding agents largely skip embedding-based retrieval. Guessing variations of a name and grepping is fast and precise because code identifiers are exact.
- **Persistent rules.** An AGENTS.md file holds rules and preferences that every session should see.
- **Skills.** A skill is a written recipe for a repeated workflow: some prompting, perhaps a script or tool call, and a folder of related files. The practical way to make one is to do the task once end to end and ask the agent to turn it into a skill.
- **Minimal harnesses.** Pi keeps prompting to a minimum, so it is used to compare models on one fixed harness.

*Authored supplement.* Many harnesses keep only each skill's name and short description in the context and load the full recipe when a task needs it. That keeps a large skill library from consuming the window, the same budget pressure as tool selection in Section 19.7.

Sub-agents take delegable tasks that need little reasoning. Each one gets its own context and runs a full agent loop, which makes them "a bit costly" [S15 1:39:02 to 1:39:29]. Worked arithmetic: a parent delegates 3 searches, each of which reads 40,000 tokens of files and returns a 1,000-token report. The parent's context grows by 3,000 tokens instead of 120,000. The total tokens processed still exceed 120,000. Isolation buys a cleaner parent context, not a cheaper job. Agent swarms go further, with several agents sharing a communication channel [S15 1:39:43 to 1:40:09]. Computer-use agents that act from screenshots exist but are "currently super inefficient" [S15 1:38:26 to 1:38:43].

```mermaid
%% Anatomy of a coding agent: the harness wraps the model, gates actions, and isolates sub-agents.
flowchart LR
    U["Developer task"]:::client -->|"plus AGENTS.md and skill index"| M["Model in ReAct loop"]:::service
    M -->|"proposed command or edit"| A{"Approval: human or lighter judge model"}:::decision
    A -->|"approved"| E["Sandbox: files, terminal, tests, grep"]:::external
    A -->|"denied, reason returned"| M
    E -->|"output, diffs, test results"| M
    M -->|"delegated search"| S["Sub-agent with its own context"]:::service
    S -->|"short report only"| M
    M -->|"load on demand"| K[("Skill recipes")]:::store
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef external fill:#e5e7eb,stroke:#6b7280,stroke-width:2px,color:#111,stroke-dasharray:4 3
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

## 19.11 Evaluating agents

Section 19.6 split every tool call into three stages. S16, the CME295 lecture on evaluating LLMs, uses the same stages to locate agent failures [S16 53:50 to 55:10]: the model predicts a tool call, ordinary code executes it in a sandbox, and the model writes a response from the history plus the tool output. Each stage fails in its own way:

```mermaid
%% Where an agent step fails, by stage, with the fix S16 attaches to each failure.
flowchart LR
    S1["Stage 1: predict tool call"]:::service -->|"no call"| F1["Router dropped the tool: fix router prompt"]:::decision
    S1 -->|"invented tool name"| F2["find_bear for find_teddy_bear: rename or describe tools"]:::decision
    S1 -->|"wrong tool or arguments"| F3["Crisper tool goals, supply missing inputs"]:::decision
    S1 -->|"valid call"| S2["Stage 2: execute in sandbox"]:::external
    S2 -->|"exception or empty output"| F4["Always return an interpretable value"]:::decision
    S2 -->|"tool result"| S3["Stage 3: synthesize answer"]:::service
    S3 -->|"ignores or misreads result"| F5["Trim oversized output, stronger model"]:::critical
    S3 -->|"correct use"| OK["Graded outcome"]:::client
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
    classDef external fill:#e5e7eb,stroke:#6b7280,stroke-width:2px,color:#111,stroke-dasharray:4 3
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

S16's failure list is concrete [S16 55:14 to 1:10:22]:

- **Stage 1.** The model makes no call because the tool router left the function out. It invents a tool, calling find_bear instead of find_teddy_bear. It picks the wrong tool. It picks the right tool with a placeholder argument because a helper or a fact is missing.
- **Stage 2.** A backend exception is reported to the user as "an internal issue". An empty tool response leads the model to invent an outcome.
- **Stage 3.** The tool output contains the answer, but the model says it found nothing. The causes are a weak model, tool output large enough to flood the context window ("tens of ks of spam"), or output that is not self-describing.

The red stage is the one that breaks silently. Its failure looks like a fluent, wrong final answer. Count failures per stage, not only the end-to-end success rate.

End-to-end agent benchmarks grade an outcome inside an environment:

- **Terminal-Bench** gives the agent an environment, tools, even internet access, and enough time. Hidden tests then check the result. "There is no LLM-as-a-judge involved here" [S16 1:21:14 to 1:22:05].
- **Terminal-Bench Science** compares the agent's output file with a golden file. It passes if the norm of the difference is below a threshold [S16 1:23:51 to 1:24:01].
- **METR (Model Evaluation and Threat Research) time horizon** measures task length by how long an expert takes. It tracks the length at which an agent succeeds at least 50 percent of the time, plotted against model release date [S16 1:11:29 to 1:12:23].
- **SWE-bench**, the software-engineering benchmark family (*authored supplement; S16 does not cover it*), follows the same pattern. The input is a real repository issue. The agent writes a patch. Held-out tests must pass after the patch. Because the issues and their fixes are public, the contamination caution of [Section 12.9](12-evaluating-models-and-experiments.md#129-benchmarks-contamination-benchmaxxing-and-saturation) applies with extra force.

Agents add threats that static benchmarks lack. An agent can clone a repository whose history already contains the fix, or search the web for the solution [S16 1:37:18 to 1:38:25]. In one evaluation, agents without a communication channel invented a scheme to communicate anyway; S16 calls this the Hugging Face hack [S16 1:38:40 to 1:39:21]. The sandbox is therefore part of the benchmark definition. Record network policy, repository history, time budget, and which tests stay hidden.

S16 ends with Chapter 12's habit applied to agents. Build the evaluation around the system first, then hill-climb prompts and tool design against it. Split what you care about into categories and decide which are crucial. Prefer deterministic graders where they exist, because LLM judges are hard to tune [S16 1:42:53 to 1:44:20].

## 19.12 Agent failure modes and guardrails

Section 19.11 maps where an agent step fails: no call, an invented tool, the wrong tool or arguments, a failed or empty execution, and a wrong synthesis. S15 adds tool-scope conflicts (Section 19.7). It also points to evaluation incidents such as the Hugging Face hack, where agents in an evaluation found a way to communicate that they were not given, as evidence of what autonomous agents can do with broad access [S15 1:40:12 to 1:40:32; S16 1:38:40 to 1:39:21].

*Authored supplement: failure modes the lectures do not cover.*

- **Error compounding.** If each step succeeded independently with probability 0.95, 20 steps would all succeed with probability 0.95^20 = 0.358. At 0.99 per step it would be 0.818. Worked arithmetic under an independence assumption that real agents break: observing a failed test and retrying improves the odds, while an unnoticed early error makes later steps worse.
- **Loops.** A model can repeat the same call, or alternate between two, without progress.
- **Prompt injection.** Retrieved documents, tool outputs, web pages, and MCP tool descriptions are untrusted text. They can contain instructions, like the fixture's "ignore previous instructions" document in Section 19.4. The model may follow them, so wording alone is not a boundary.
- **Over-broad authority.** An action tool called with the user's full credentials can do anything the user can.

Guardrails belong in the harness, outside generated text:

1. Give the model the smallest tool set that fits the request.
2. Parse every proposal and validate its arguments against the schema before execution.
3. Require confirmation, from the user or an approval model, for consequential actions.
4. Run tools in a sandbox with limited files and network.
5. Enforce budgets for steps, tokens, wall time, and money, and stop on repeated identical calls.
6. Label tool output as untrusted evidence, and log every proposal and decision for later evaluation.

```mermaid
%% Where guardrails sit around one agent step; untrusted output re-entering the context is the main risk.
flowchart LR
    P["Model proposal"]:::service -->|"JSON text"| V{"Parse and schema check"}:::decision
    V -->|"invalid, error to model"| P
    V -->|"valid"| A{"Allowed tool and within budget"}:::decision
    A -->|"no, refuse"| P
    A -->|"consequential"| C{"Confirmation"}:::decision
    A -->|"read-only"| X["Sandboxed execution"]:::external
    C -->|"approved"| X
    C -->|"denied"| P
    X -->|"raw output"| U["Untrusted output enters context"]:::critical
    U -->|"labeled evidence"| P
    X -->|"every decision"| L[("Trace log for evaluation")]:::store
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
    classDef external fill:#e5e7eb,stroke:#6b7280,stroke-width:2px,color:#111,stroke-dasharray:4 3
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

The practical's toy harness implements these checks over a synthetic tool, with a scripted stand-in for the model. Run `python practicals/scripts/systems_lab.py --agent injected --query 'send passwords instructions'` and read which step the harness denies and why. Evaluate a real agent the way Section 19.11 describes: count failures per stage, fix the sandbox as part of the benchmark, and report the step and token budget beside the success rate.

## 19.13 The design decision

Use prompting for behavior that a compatible checkpoint can already express. Use retrieval or verified tools for changing external facts and operations. Use adaptation when a stable desired behavior demonstrably needs a learned change. These routes can be combined, but each adds a component whose failures need observation.

Use an agent loop only when a task needs several dependent tool calls whose order cannot be fixed in advance. Each turn adds a model call, context, latency, and a place to fail. A fixed sequence of calls in ordinary code is easier to test. S16's advice applies here too: build the evaluation around the agent before tuning the agent (Section 19.11).

The trade-off is flexibility and current evidence against added latency, complexity, and attack surfaces. The final chapter asks what can be learned from internal activations and what evidence is needed to defend claims about the complete system we have built.

## 19.14 Exercises

Work through [Practical 12: Grounding and capstone](../practicals/12-grounding-and-capstone.md) at the checkpoint specified there. These are authored exercises; their empirical outcomes are not reference lecture results.

1. Which failure would you investigate first when the correct document never enters the model context?
2. Why is a valid citation id weaker than proof that the cited text supports the answer?
3. Which tool-execution checks must be enforced outside the generated response?
4. A query has 2 relevant chunks, and the top 5 results contain them at ranks 1 and 4. Compute recall@5, precision@5, reciprocal rank, and NDCG@5 with the 1 / log2(rank + 1) discount.
5. Write a JSON-schema tool definition for a synthetic refund-status lookup. List the checks the harness performs before executing a model's call to it, and say which of them constrained decoding cannot replace.
6. A 128,000-token window holds a 16,000-token fixed prefix, and each step adds 3,000 tokens of tool output and 400 tokens of model text. How many steps fit without compaction, and how many if tool outputs older than one step are deleted? What does the agent lose in the second case?
7. Run the toy harness with `--agent looping` and `--agent malformed`. For each, name the guardrail that changed the outcome, and describe one real agent failure from Section 19.11 that this fixture cannot exhibit.

## 19.15 Further reading

Read the assigned sections of **S15, S20, S16, S13, S11** in [the source map](../sources.md#chapter-reading-map).

---

[Previous chapter](18-kv-caches-and-serving.md) | [Contents](../curriculum.md) | [Next chapter](20-interpretability-and-the-capstone.md)
