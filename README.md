# Launch Date Proof

A standalone GenLayer Intelligent Contract for communities and release trackers that need to reconcile two public records of a launch date. The deployer pins the launch event and two HTTPS evidence pages. Anyone can refresh the evidence without changing the sources. Consumers receive a status, a date when confirmed, and both evidence URLs with their individual findings.

## How it works

Each validator independently renders both pages and uses an LLM to locate an exact excerpt supporting the specified launch event. The contract checks that each excerpt appears in the source and derives an ISO date from the excerpt with deterministic Python. GenLayer strict equivalence compares the pair of normalized findings in source order. The contract derives the verdict from that pair and records it under the next revision. Two pages that give different dates produce a conflicting verdict even when validators agree about what both pages say.

| Status | Meaning |
| --- | --- |
| `UNVERIFIED` | No check has been recorded |
| `CONFIRMED` | Both sources give the same exact day |
| `INSUFFICIENT` | At least one source lacks qualifying date evidence |
| `CONFLICTING` | The two sources give different exact days |

The evidence format supports ISO dates and English month names. Select short, stable pages on trusted hosts. Hosts may share ownership. The contract records the evidence observed at a revision and depends on the accuracy of those sources and the validators' semantic extraction. Invalid model output or an unavailable source can prevent an update. Clients should inspect transaction execution and retrieve the expected revision before consuming the result.

## Run the tests

From this folder with Python 3.12 or newer:

```sh
python -m unittest discover -s tests -v
```

The tests execute the contract methods with mocked GenLayer APIs, web pages and LLM responses. They cover matching sources, missing evidence, conflicting dates, ungrounded model output and stale revisions. The consensus stub runs the observation twice. A live GenLayer deployment is required to exercise actual GenVM execution and validator consensus.

## Deploy and inspect on stable Studionet

1. Open [GenLayer Studio](https://studio.genlayer.com/) on stable Studionet (chain ID 61999). Load `contracts/launch_date_proof.py` in the contract editor.
2. Supply the event name and two evidence pages. For a historical smoke test, use `Ethereum Frontier mainnet launch`, `https://ethereum.org/10years/` and `https://blog.ethereum.org/en/2015/07/30/ethereum-launches`. The expected historical date is `2015-07-30` if both pages yield qualifying excerpts.
3. Deploy with a funded test account. Once finalized, run the free `get_result()` view and look for `UNVERIFIED`, revision 0.
4. Send `check_sources(0)`, wait for finalization and inspect the execution result. Read `get_result()` again. A successful write should advance the revision to 1. Save the contract address and both transaction links before preparing a submission.

The stable Studionet balance is separate from the 4221 public testnet balance. See the [network documentation](https://docs.genlayer.com/developers/networks) and [Studio documentation](https://docs.genlayer.com/developers/intelligent-contracts/tools/genlayer-studio).
