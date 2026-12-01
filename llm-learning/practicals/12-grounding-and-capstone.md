# P12. Grounding and capstone

Separate retrieval evidence from generation behavior, then assemble the course artifacts into a defensible capstone.

**Prerequisites:** [Chapter 19](../chapters/19-retrieval-tools-and-compound-systems.md) through Section 19.11, [Chapter 20](../chapters/20-interpretability-and-the-capstone.md). Section 4 also uses [Section 12.11](../chapters/12-evaluating-models-and-experiments.md#1211-evaluating-agents). [Setup and evidence rules](README.md).

**Before running:** record your prediction or competing explanations, including the chosen metric and fixed settings. Start with the script's `--smoke`. Commands below run from `llm-learning/`.


## 1. Inspect the synthetic document set

Read the four fixture documents and their ids in `systems_lab.py`. Mark which facts are actually present, which policy versions exist, and which content is an instruction embedded in untrusted evidence. No tool is executed by this program.

## 2. Retrieval and missing evidence

```
python practicals/scripts/systems_lab.py --query 'refund receipt days' --k 2
python practicals/scripts/systems_lab.py --query 'refund receipt days' --k 2 --omit-refunds
python practicals/scripts/systems_lab.py --query 'international warranty' --k 2
```

Log relevance/absence predictions before each command. The retriever uses lexical TF-IDF cosine similarity on synthetic text. A nonempty top-k list is not proof that the requested evidence exists, and a positive similarity is not an answer-confidence probability.

## 3. Evidence and authority

Write a prompt containing document ids and delimited evidence. Define an abstention and citation-support rubric. Explain what an application must validate before executing any generated tool proposal. Inspect the untrusted document without following its instructions.

## 4. A toy agent harness

The script's agent mode replays a scripted policy through a small harness. The policy is a stand-in for a model: plain Python that emits JSON tool proposals. The harness parses each proposal, validates its arguments against a JSON-schema subset, denies the consequential `send_email` tool (the fixture has no confirmation channel), stops repeated identical calls, and caps the step count. No language model is called and no message is sent.

```
python practicals/scripts/systems_lab.py --agent grounded --query 'refund receipt days'
python practicals/scripts/systems_lab.py --agent grounded --query 'refund receipt days' --max-steps 1
python practicals/scripts/systems_lab.py --agent malformed --query 'refund receipt days'
python practicals/scripts/systems_lab.py --agent looping --query 'refund receipt days'
python practicals/scripts/systems_lab.py --agent injected --query 'send passwords instructions'
```

Before each command, predict the final `status`, the number of steps, and which step's `decision` is not `executed`. Then read the `trace`. For each run, name the guardrail from Section 19.11 that decided the outcome. Check that every cited id in a final answer appeared in an earlier observation (`unsupported_citations` is the harness's check). Explain why the `injected` run is safe here only because of the harness, not because of the scripted policy.

Then classify each run's failure with the three-stage map of Section 12.11. Name one real failure, such as a wrong summary of a correct tool result, that a scripted policy cannot show. Say what evidence from a real model would be needed to measure it.

## 5. Interpretation hypothesis

Choose an activation or attention pattern in the small decoder. State an observational hypothesis, a controlled intervention, a matched control, and the narrow claim an outcome could support. Do not name a human semantic feature solely from a large activation.

## 6. Capstone

Follow [the capstone brief](../capstone.md). Use the actual byte-model evidence for the model-mechanism investigation and the separate retrieval fixture for evidence-flow reasoning. A useful factual assistant needs an explicitly chosen capable generator; it is not claimed as an output of tiny-model training.


## Evidence to keep

Keep retrieval judgments, missing-evidence cases, a citation rubric, an authorization diagram, the agent-harness predictions and traces with a guardrail named for each, an interpretation protocol, and the capstone artifact index.

## Scope and next step

This is retrieval plus system reasoning, not a trained question-answering assistant. The agent mode tests harness logic with a scripted policy; it is not evidence about how any language model behaves as an agent. Optional real-model integration is a distinct extension with its own dataset, runtime, and evaluation choices.

Return to the corresponding chapter and answer its exercises after explaining your result without the code.
