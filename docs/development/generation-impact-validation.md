# Generation impact: integration and validation

This records the dependency/reuse foundation for [#355](https://github.com/ThinkFlowLab/OpenDirector/issues/355). User-facing instructions and state meanings are available in both languages in the [CLI guide](../guides/cli.md). It does not establish completion of the full long-video workflow.

## Upstream boundary, checked 2026-11-23

- The isolated implementation starts at upstream `main` `52102ed03d74d08f52face27113fc9d44e283216`. No commits from the local issue-87 branch were carried in.
- Before updating [PR #480](https://github.com/ThinkFlowLab/OpenDirector/pull/480), the branch integrates upstream `main` `8258d4b016496d81a7c824e4cdfa42f3c840d5eb`. This includes [#479](https://github.com/ThinkFlowLab/OpenDirector/pull/479)'s published node workflow and `control` references; the impact contract now accepts that role. Those node operations do not supply the separate #212 workbench service/schema described below.
- The final synchronization also integrates `main` `63279266d7587761399647c61c53f104c76f66f5`, which advanced during validation. The query union retains both upstream `job.status` and this PR's `generation.impact`; both documentation index entries and both error-code sets are retained.
- [#342](https://github.com/ThinkFlowLab/OpenDirector/pull/342) was open at `f9993a1fb9db103ab028103859d26bdf93f4935d`. Its public patch provides H3 compilation, storyboard audit/QC and shot revision, not an adopted-input impact/reuse query. This change reuses existing execution snapshots, input resolution, asset verification and query dispatch.
- [#212's progress report](https://github.com/ThinkFlowLab/OpenDirector/issues/212#issuecomment-6821432061) describes a separate workbench service and editor document. The public branch/PR searches and the [interface request](https://github.com/ThinkFlowLab/OpenDirector/issues/355#issuecomment-7116407885) did not provide a runnable workbench branch or schema. No reply was present on recheck. Overlap with that unpublished implementation remains unconfirmed.
- Client and bilingual display strings are ready; visible workbench integration and a browser language-switch acceptance remain pending #212. No second workbench or speculative workbench document adapter was added.

客户端与双语词条已就绪，工作台可见接入待 #212 提供公共代码及真实契约；本记录不宣称完整 #355、真实 H3 生成质量或续写缓存恢复已验收。

## Shared integration contract

Use `generation.impact` through `POST /api/creation/projects/{projectId}/queries`, the existing Agent query tool, or `opendirector --project PROJECT_UUID query generation.impact --file impact-query.json`. The HTTP request uses the existing local-API request-header protection. No editing session is required.

- Query and report definitions: [commands.py](../../packages/core/src/opendirector/domain/creation/commands.py), [impact.py](../../packages/core/src/opendirector/domain/creation/impact.py), [generated TypeScript](../../apps/web/src/contracts/generated.ts).
- Frontend: `CreationClient.generationImpact(rootSpecIds, { signal, maxNodes })` in [creationClient.ts](../../apps/web/src/backend/creationClient.ts). The options are optional. It performs a read without installing the response as a project snapshot or entering the mutation queue.
- Display: pass stable states/reasons to `generationImpactText(code, t)` in [generationImpactText.ts](../../apps/web/src/backend/generationImpactText.ts). Unknown codes have a translated fallback; no provider payload is rendered.
- Show both `inputState` and `reuseState`, the reasons and original `baselineJobId`/`activeJobIds`. Retain `projectVersion`, `eventCursor` and object revisions for context; they do not reserve a future edit. Any workbench action continues through existing commands with current versions, locks and authorization.
- Reports cover all project generation configurations. `relation` is relative to the requested roots; `timelineConsumers` covers only those roots and their downstream configurations. Consumers are discriminated as `clip` with `clipId`, or `text_overlay` with `overlayId`. Fixed asset usage and source associations are review evidence, not automatic replacement instructions. Recoverable failures and unresolved cancellations retain their original `activeJobIds`.

`projectVersion` and `eventCursor` identify one authoritative project snapshot only. The model catalog is read under its own lock, and effective input rules also use independently read capability observations. These reads do not form one atomic project-and-model snapshot: configuration or observation changes during the query can affect the comparison without changing the reported project version. The report describes observed reuse evidence, not reserved inputs. A subsequent generation submission still resolves and validates its actual inputs through the existing acceptance path.

Timeline asset associations include historical results and unadopted candidates when the timeline actually retains those assets. `association` describes how a usage relates to a generation spec, not whether its asset is currently adopted. Reuse comparison continues to use the successful Job behind `currentResultId`; including a candidate's timeline usage does not adopt it or add a live generation dependency.

A timeline source association follows the document's explicit source-node identity, including a generation node with a material override. The clip retains its actual asset; an override-only asset without that connection is not associated with the spec. Generation dependency edges instead resolve the node's current output: a material override supplies an asset without following the spec. These two relationships answer different questions and neither authorizes replacement.

`pending_upstream` and upstream uncertainty both propagate transitively through current follow dependencies. The evidence retained in each item's `upstreamSpecIds` and reasons is direct only; this bounds the report without limiting propagation to one hop. The four-node chain regression covers both states and reversed spec storage order.

### Recorded request and response

The [request](fixtures/generation-impact-request.json) and [response](fixtures/generation-impact-response.json) were captured from `test_reopenable_dependency_case_uses_real_commands_and_files` after editing B's prompt. These UUIDs belong to an isolated test project; substitute IDs from your own project to execute a query. The HTTP sample includes the envelope; the CLI parameter file contains just `rootSpecIds` and optional `maxNodes`.

| Test object | Spec ID | Current inputs | Reuse | Relation |
| --- | --- | --- | --- | --- |
| A | `9264a3d1-0870-4c79-af14-35ce50eaf4e9` | equal | reusable | independent |
| B | `56d1b593-545a-4cb9-8903-fbf620101873` | changed | stale | root |
| C | `2997eb24-2271-4595-aebc-f336c55a92fe` | equal | pending_upstream | downstream |
| D | `39390819-baf0-47cc-bc4e-dceb4fbb51b7` | equal | reusable | independent |

A is an upstream dependency of B, but is not downstream of the requested B root. The timeline contains B/C/D; the response lists B/C consumers with their retained assets and source associations. D remains outside the requested downstream scope. The report contains IDs, fingerprints and controlled field paths, not prompts, provider URLs, credentials, local paths or raw adapter data.

## Coverage decisions

Current active `follow_current` references determine propagation. Pinned inputs, overrides, candidates, display changes and historical Job usage do not create spurious live edges. `context_only` inputs do not propagate future upstream changes; the existing shared fingerprint still decides their current equality after actual adoption.

Subject slots retain assets in their editor document. Their `inputConnections` do not establish live generation-follow semantics. The report keeps document/item/asset evidence without inferring upstream specs from identical bytes or old provenance. Any future #212/#354 slot adapter must explicitly define its live binding semantics.

The comparison uses the same frozen inputs as generation acceptance. Known adapter output settings and generated random seeds remain execution facts. Unknown adapter extension fields or missing saved model rules prevent a reuse claim. Current storage has no reconstructable guide/window/direction plan for external workflows; a future persisted field needs explicit comparison coverage. `reusable` means the registered existing output can be reused under the compared inputs, not a remote cache hit or deterministic new generation.

Inputs are bounded to 100 distinct roots, at most 10,000 configurations (default budget 2,000), and 20,000 active references/expanded edges. Timeline consumers and retained Job IDs share a combined evidence limit of 20,000 entries. A limit error returns no partial success, and HTTP and Agent preserve its stable code. Unresolved dependencies and cycles remain explicit uncertainty, including dependent nodes; no execution order or retry command is invented.

The two 20,000 limits govern independent collections, so neither constant is derived from the other:

| Constant | Counted entries | Relationship |
| --- | --- | --- |
| `MAX_IMPACT_EDGES` in [creation_impact.py](../../packages/core/src/opendirector/application/creation/creation_impact.py) | Active references before resolution, and expanded dependency edges after resolution | Each collection must be at or below the limit; their counts are not added together. A subject reference can expand to multiple asset edges. |
| `GENERATION_IMPACT_EVIDENCE_LIMIT` in `domain/rule_facts.py` | Retained active/recoverable Job IDs across the project plus timeline consumers in the requested downstream scope | These two counts share one combined budget; dependency edges do not consume it. |

Both budgets currently equal 20,000, but changing one does not change the other. Increasing `maxNodes` affects only the configuration budget. Every applicable budget must pass before a report is returned.

HTTP and Agent queries read the generation service's existing capability observations without refreshing them. Repeated queries reuse the safe asset reader's bounded file-signature verification cache; replaced or deleted files are checked again. Project directory resolution remains under the existing storage lock. This does not introduce a new persistent index or claim a measured production throughput improvement.

Direct application callers can pass shared `assets` to `CreationCanvas` and the owning service as `generation` to `query` or `query_snapshot`. The query uses the service's local engine registry. An explicit query-level `availability` takes precedence over the constructor value, followed by the generation service's observations. A standalone reader closes its own probe after capturing local rules. Without the registry it cannot confirm a previously managed recipe for the same model configuration.

Impact error copy is maintained in [impact_messages.py](../../packages/core/src/opendirector/domain/creation/impact_messages.py). Application guards reference the catalog while retaining their existing error codes. The HTTP boundary matches both the code and catalog fallback to preserve specific English guidance for `invalid_input` and `missing_object`. Other operations retain their shared generic translations; error codes and HTTP status handling remain unchanged.

If a clip is explicitly connected through an ordinary material node containing a related result, the report retains that node's `sourceItemId` alongside its exact asset usage. Its `association` remains `asset`: the source identity records the document connection without creating a live generation dependency. Clips without a source connection retain a null `sourceItemId`.

## Reproducible validation

Run with Python 3.12 and the Node version in `.nvmrc`, using the [validation guide](validation.md) for setup:

```bash
PYTHONPATH=packages/core/src:apps/api/src:tests .venv/bin/python -m pytest tests/python/creation/test_generation_impact.py tests/python/creation/test_generation_impact_queries.py -q
node --test tests/web/creation/generationImpact.test.ts tests/web/creation/creationClient.test.ts
.venv/bin/python scripts/generate_contracts.py --check
PYTHONPATH=packages/core/src:apps/api/src .venv/bin/lint-imports
npm run check:i18n
npm run build
```

The Python scenario uses real small PNG files, real command acceptance, immutable Job inputs, candidate generation, result adoption, pinning, timeline creation and a fresh project service after reopen. Only model execution is doubled. It verifies query equality across HTTP/Agent/CLI, file and project immutability, one project/catalog read, unavailable output files, foreign-project roots, limits, cycles and a 1,200-node graph. Frontend tests switch the active locale through English and Chinese for all declared report codes and verify typed read behavior while a newer project snapshot arrives.

No live GPU/commercial provider was called. The workbench UI, native visual Harness matrix, browser export and remote continuation caches are separate acceptance scopes; they are not proven by these fixtures.

### Recorded final checks, 2026-11-23

Code under test: `b00b780e9a6260b2169ec27206c3985519e4740d`, on macOS with Python 3.12.10, pytest 9.2.0 and Node 24.22.1. The full run started while that commit finalized, so its profile header records parent `81b9643f`. The reviewed staged diff and the final commit delta have the same SHA-256, `569705ca00960a4fb8c82fb5b823a723d2cc2db4f658ca7b30aa1f1b45fcaa6d`; source files did not change during this run.

| Check | Observed result |
| --- | --- |
| Complete CPU suite with `OPENDIRECTOR_REAL_CLI=1` | 2,960 passed, 111 skipped, 1 dependency deprecation warning; 497.79 seconds |
| Complete layer inventory audit | 3,071 collected, 152/152 required representatives passed, 18 capabilities |
| Impact domain and query cases within that run | 61 passed |
| Actual bundled OpenCode binary with a test model gateway, within that run | 7 passed, 2 Windows-specific cases skipped |
| Complete frontend suite | 962 passed |
| Locale check | 3,352 keys, 0 problems |
| Type checking and production build | Passed; existing large-chunk advisory remains |
| Contract generation, import boundaries and branch static hooks | Passed; 4 import contracts kept |
| Browser locale and manifest inventories | Passed; these checks do not execute browser journeys |

The 111 skips cover unavailable/opt-in native Harness executions and Windows-specific behavior on macOS. The first full run, before review fixes, had one failure: `test_rejects_removed_runtime_and_invalid_selection_before_acceptance` returned 503 during the default runtime check instead of 409. Its isolated repeat passed, and the final complete run passed it in 7.94 seconds. Runtime code was not changed to hide this observation. An intermediate run was interrupted to finish a generated TypeScript input-type correction and is not counted as successful validation.

To repeat the full execution and its inventory check after environment setup:

```bash
OPENDIRECTOR_REAL_CLI=1 PYTHONPATH=packages/core/src:apps/api/src:tests .venv/bin/python -m pytest tests -q -ra -m cpu --ci-profile=test-results/impact-python.json
.venv/bin/python scripts/ci/check_test_layers.py --profile test-results/impact-python.json --require-executed
npm test
```

One independent review identified seven important gaps: shared capability observations, text overlay consumers, recoverable Job identities, the browser node budget, structured Agent errors, a retained-evidence budget, and safe verification-cache reuse. Each was covered by a failing regression before its correction; the final suite above includes the corrected cases. Review and the first full test run ran concurrently; the complete suite was rerun after fixes. No second review was used as a substitute for regression tests.

### Material source identity follow-up, 2026-11-23

The material-node regression initially failed because `sourceItemId` was null; the generation-node case passed. The correction retains the existing connected source identity independently of whether that source follows a generation spec. The regression verifies the retained B1 asset after B2 adoption, both source roles, a clip without a connection, the unchanged A → B → C dependency graph and an unchanged project snapshot.

After this correction, `tests/python/creation/test_generation_impact.py`, `tests/python/creation/test_generation_impact_queries.py` and `tests/python/core/test_creation_contracts.py` passed together: 141 cases, with the same dependency deprecation warning. The frontend impact/client tests passed 34 cases; generated contracts and all four import boundaries passed. These focused checks cover the follow-up; the complete CPU/frontend counts above belong to the earlier recorded revision.

### Contract and message review follow-up, 2026-11-23

The follow-up to `79e25cc4` clarifies independent project/model/capability reads and the inclusion of actual historical/candidate timeline usages in contract descriptions and bilingual CLI guidance. Schema changes are descriptions only. It also moves impact error copy into a catalog while preserving stable codes, generic boundary translations and status handling. Graph validation and the deferred workbench integration are unchanged.

The candidate-usage regression and expanded missing-object language assertions passed before the message extraction. After the changes, the impact, shared-query, creation-contract and localization modules passed together: 150 cases, with the existing dependency deprecation warning. Frontend impact/client tests passed 34 cases. Contract generation, all four import boundaries, i18n (3,352 keys, zero problems), type checking and the production build passed; the existing chunk-size advisory remains. These focused checks cover this follow-up and do not replace the earlier recorded full-suite evidence.

### Upstream integration and complete review validation, 2026-11-24

The tested tree combines review follow-up `65082d7f` with upstream `main` `8258d4b0`. Upstream's published structure-control input adds the `control` reference role. Its impact-query regression first failed with a contract validation error, then passed after the report contract accepted that role and the generated contracts were refreshed. The regression checks an effective material input's source identity and asset identity without inferring a generation source. It does not qualify remote control-result caches or relax conservative handling of unknown adapter fields.

The complete checks below ran against the merged implementation before its merge commit, so the CPU profile records first parent `65082d7f`. Source files stayed unchanged throughout the final full run; only this evidence record was completed afterward. Environment: macOS, Python 3.12.10, pytest 9.2.0 and Node 24.22.1.

| Check | Observed result |
| --- | --- |
| Complete CPU suite with `OPENDIRECTOR_REAL_CLI=1` | 2,970 passed, 111 skipped, 1 dependency deprecation warning; 555.76 seconds |
| Complete layer inventory audit with execution required | 3,081 collected, 152/152 required representatives passed, 18 capabilities |
| Complete frontend suite | 973 passed; 18.49 seconds |
| Locale check | 3,367 keys, 0 problems |
| Type checking and production build | Passed; existing large-chunk advisory remains |
| Contract generation and import boundaries | Passed; 4 import contracts kept |

The first complete run of this merged tree had one setup error: the worker for `test_real_opencode_native_visual_input[image-model]` received HTTP 503 before its model-input assertions, leaving 2,969 passed and 111 skipped. Its isolated repeat passed in 15.83 seconds, and the final complete run above passed. The available failure output does not establish the cause of the 503. Runtime code, timeout limits and assertions were not changed to hide it. The 111 skips cover unavailable/opt-in native Harness executions and Windows-specific behavior on macOS; no live GPU/provider or new browser workbench acceptance is claimed.

The final CPU execution profile is `test-results/impact-review-python-final.json`; audit it with `scripts/ci/check_test_layers.py --profile test-results/impact-review-python-final.json --require-executed`. Logs and profiles are local ignored artifacts, not prerequisites for using the shared query.

### Final upstream conflict resolution, 2026-11-24

After publishing `35e2fd9c`, the remote check found that `main` had advanced to `63279266`. Integrating it required combining the documentation index and query/error-code unions, then regenerating the shared contracts. One hundred other staged paths exactly matched upstream blobs. The affected query wiring retains shared capability and asset services through HTTP, Agent and the frontend client.

The merged tree passed 351 Python regressions across impact queries, contracts, localization, Agent gateway/metadata, CLI, HTTP creation, canvas/assets/history services and rule facts (39.09 seconds, one dependency deprecation warning). The complete frontend suite passed 981 cases (13.65 seconds). Contract generation, all four import boundaries, i18n (3,377 keys, zero problems), type checking and the production build passed; the existing chunk-size advisory remains.

These focused Python checks validate the final conflict resolution. The 2,970-pass complete CPU run above belongs to `35e2fd9c` before this last upstream integration; it is not a full-suite result for the final merge. No additional workbench browser acceptance is claimed.

```bash
PYTHONPATH=packages/core/src:apps/api/src:tests .venv/bin/python -m pytest tests/python/creation/test_generation_impact.py tests/python/creation/test_generation_impact_queries.py tests/python/core/test_creation_contracts.py tests/python/docs/test_localization.py tests/python/agent/test_agent_gateway.py tests/python/core/test_cli.py tests/python/core/test_creation_api.py tests/python/creation/test_creation_canvas_service.py tests/python/assets/test_creation_assets.py tests/python/creation/test_creation_history_service.py tests/python/agent/test_agent_metadata.py tests/python/core/test_rule_facts.py -q
npm test
```

### CodeQL upload assessment, 2026-11-28

The CodeQL check on `7b4eef0ec2f4172a091b39d28a8669e0fb090449` reported one new medium-severity alert, **File data in outbound network request**, at `src/backend/api.ts:133`. Its annotation lists nine file-data sources without their expanded traces. The [official `js/file-access-to-http` rule](https://codeql.github.com/codeql-query-help/javascript/js-file-access-to-http/) detects file contents reaching HTTP and asks whether that transfer is intended; the presence of that flow alone does not establish unintended disclosure.

The inspected paths are expected uploads, so the assessment for those paths is a false positive:

- User-selected or generated media passes through `CreationProjection.importFile` / `importResource`, tool asset upload, and `CreationClient.importBlob`. The helper sends bytes as the PUT body to `/api/creation/projects/{projectId}/uploads/{handle}`. The filename is encoded into `X-Asset-Name`; neither it nor the bytes chooses a request host. Registration uses the existing `asset.import` command afterward.
- `createVoice` puts the selected audio and form values into multipart data and sends it to `/api/voices`; the model ID is encoded with `URLSearchParams`. This is the explicit voice-upload workflow, whose configured provider use is a separate backend operation.
- `request` uses a root-relative `/api` destination. The web proxy's target is application configuration, not file data. The desktop proxy checks the owned app/Host origins, strips caller credentials, sets `redirect: 'manual'`, and rejects redirects. Its Host credential is attached only to that owned target.
- `tests/web/assets/apiFileTransfer.test.ts` exercises the production upload/request functions with synthetic bytes over real loopback HTTP. URL-like filenames, file contents and form values remain data; the asset PUT and multipart voice POST retain their application API paths. A pre-aborted asset upload sends no request. Asset registration is deliberately stopped after transport, so this does not claim real media validation or provider execution. `apps/desktop/tests/host.test.mjs` independently covers foreign-origin rejection, redirect rejection and streamed uploads.

The code-scanning alert API returned HTTP 403, and the Actions run exposed no downloadable SARIF artifact. Therefore the nine individual CodeQL traces could not be matched exhaustively to callers. This is a source-and-transport assessment of the inspected paths, not a claim that all nine traces were retrieved or that CodeQL was rerun locally. No alert was dismissed and no suppression, request-routing change or security-threshold change was made.

**中文结论：** 已核对的文件上传路径属于用户选择素材后的预期传输，文件内容、文件名和表单值不决定请求主机，因此这些路径按误报处理。判断依据包括固定应用 API 路径、桌面代理的来源及重定向检查，以及真实本机 HTTP 传输测试。GitHub 完整告警接口返回 403，无法逐一取得九条数据流；本记录不宣称完成全部路径的 CodeQL 复扫，也没有关闭或屏蔽告警。

Reproduce the transport checks after installing the desktop package's locked dependencies:

```bash
node --test tests/web/assets/apiFileTransfer.test.ts apps/desktop/tests/host.test.mjs
```

### Upstream presets and limit documentation, 2026-11-28

This follow-up integrates upstream `main` `b834c01de0fa25752f11a9a7bfd38eabcb2ef8fe`. #212 and #342 were still open on recheck; their previously recorded workbench boundary remains unchanged. The two independent 20,000-entry budgets are now distinguished beside their constants, in the coverage table above, and in both languages of the CLI guide.

The merge exposed an interaction with upstream image presets: retaining the older shared snapshot builder dropped `presetPrompt` from accepted execution evidence and made unchanged preset results appear stale. The upstream acceptance test and a new impact regression both failed before the correction. Acceptance and impact comparison now freeze the same preset instructions and reuse the same transmitted-asset ordering. The report can identify `presetPrompt` as an allowlisted changed section without returning its content. Tests cover both unchanged presets and revised instruction text while preserving historical Job snapshots.

The first complete CPU attempt was interrupted after three new upstream Agent timing tests failed with `AF_UNIX path too long` under macOS's default temporary directory. The interrupted run also marked its in-progress native visual fixture failed and hit a pytest teardown error; it is not successful validation. The timing module then passed all 10 cases with a fresh short `--basetemp` under `/tmp`. Subsequent complete validation uses a unique short directory, without changing application code, test assertions or timeouts for that environment constraint.

The first desktop proxy test invocation could not import its missing `zod` dependency. The configured registries timed out during installation. The exact locked 4.4.3 archive was downloaded from the public npm registry, its SHA-512 was checked against `apps/desktop/package-lock.json`, and the desktop production dependency was installed offline with scripts disabled. No lockfile or registry configuration changed. The repeated upload/proxy checks passed all 9 cases.

The final complete run tested the merged implementation before its commit, so the profile records first parent `7b4eef0e`. The source diff against that parent plus the new upload test had SHA-256 `070fdfe0e3e9c9f3c6f0d15a4103bfd38c91e5cdc08f04ac0dc6310200410969` before and after execution. Source files remained unchanged; this evidence record was completed afterward. Environment: macOS, Python 3.12.10, pytest 9.2.0 and Node 24.22.1.

| Check | Observed result |
| --- | --- |
| Complete CPU suite with `OPENDIRECTOR_REAL_CLI=1` and short isolated temporary directory | 3,190 passed, 111 skipped, 1 dependency deprecation warning; 667.23 seconds |
| Complete layer inventory audit with execution required | 3,301 collected, 152/152 required representatives passed, 18 capabilities |
| Impact domain and query tests within the complete run | 65 passed |
| Focused impact/query, acceptance, contract and localization regressions | 179 passed; 36.15 seconds |
| Complete frontend suite | 1,029 passed; 15.91 seconds |
| Real HTTP upload and desktop Host/proxy checks | 9 passed |
| Locale check | 3,439 keys, 0 problems |
| Type checking and production build | Passed; existing large-chunk advisory remains |
| Generated contracts, import boundaries and PR file static checks | Passed; 4 import contracts kept |
| Browser locale and manifest inventories | Passed; these do not execute browser journeys |

The native visual tests used the actual bundled OpenCode executable with a test model gateway and passed in this complete run. The 111 skips retain the platform/opt-in native Harness boundaries described above. No live GPU/commercial provider or additional workbench browser acceptance is claimed.

The complete execution profile is `test-results/impact-nov28-python-final.json`; logs and profiles remain ignored local artifacts. On macOS, use a fresh short temporary path to reproduce the full run and inventory audit:

```bash
impact_test_base=$(mktemp -d /tmp/od480.XXXXXX)
OPENDIRECTOR_REAL_CLI=1 PYTHONPATH=packages/core/src:apps/api/src:tests .venv/bin/python -m pytest tests -q -ra -m cpu --basetemp="$impact_test_base" --ci-profile=test-results/impact-nov28-python-final.json
.venv/bin/python scripts/ci/check_test_layers.py --profile test-results/impact-nov28-python-final.json --require-executed
```

### Pipeline query conflict resolution, 2026-11-29

The [latest maintainer comment](https://github.com/ThinkFlowLab/OpenDirector/pull/480#issuecomment-7253298076) requested conflict resolution after upstream advanced. This integration combines PR tip `b1c45455` with upstream `main` `6e0b22ad9e462faf5275567733a7746d5c4f1331` in the same isolated worktree. The issue-87-only commits remain excluded.

The five conflicted files cover Agent query dispatch, the query union, the contract generator's module list, and its two generated outputs. The resolved union retains `generation.impact` and all three upstream Pipeline query types. Agent and HTTP impact queries retain shared capability observations and asset services; Pipeline queries retain their existing executor. Contract generation includes both `impact` and `pipeline` modules. Upstream's nested Pipeline scope schema projection and published project reads are preserved.

The Pipeline planner compiles execution steps and applies its own cache policy. The impact report remains read-only adopted-execution and timeline-use evidence; this merge does not make either API call the other or claim equivalent cache decisions. The #212 workbench integration boundary remains in place.

Before this integration, all 13 GitHub checks passed on `b1c45455`. CodeQL still annotated the previously assessed file-upload flow at `src/backend/api.ts:108`, with the same nine source references and no expanded traces. The two Actions Node 20 deprecation annotations come from workflows identical to upstream, whose jobs succeeded under Node 24. A successful CodeQL check does not mean its alert was cleared.

Validation of the merged implementation, before its merge commit:

| Check | Observed result |
| --- | --- |
| Impact/query, acceptance, contracts, query schema, Pipeline, HTTP, canvas, asset and storage regressions | 361 passed; 44.74 seconds |
| Agent metadata/gateway, CLI and localization regressions | 83 passed; 7.47 seconds |
| Complete frontend suite | 1,037 passed; 14.52 seconds |
| Generated contracts and import boundaries | Passed; 4 import contracts kept |
| Locale check | 3,486 keys, 0 problems |
| Type checking and production build | Passed; existing large-chunk advisory remains |
| Browser locale and manifest inventories | Passed; 93 pages / 99 manifest entries, without executing browser journeys |

The two Python runs cover 444 distinct cases and retain the existing dependency deprecation warning. They validate the affected integration paths; the earlier 3,190-pass complete CPU run belongs to `b1c45455`, not this merge. No additional live provider or workbench browser acceptance is claimed.

```bash
PYTHONPATH=packages/core/src:apps/api/src:tests .venv/bin/python -m pytest tests/python/creation/test_generation_impact.py tests/python/creation/test_generation_impact_queries.py tests/python/creation/test_creation_generation_service.py tests/python/core/test_creation_contracts.py tests/python/agent/test_query_guidance.py tests/python/creation/test_pipeline.py tests/python/core/test_creation_api.py tests/python/creation/test_creation_canvas_service.py tests/python/assets/test_creation_assets.py tests/python/core/test_creation_storage.py -q
PYTHONPATH=packages/core/src:apps/api/src:tests .venv/bin/python -m pytest tests/python/agent/test_agent_metadata.py tests/python/agent/test_agent_gateway.py tests/python/core/test_cli.py tests/python/docs/test_localization.py -q
npm test
```

### Keyframe integration and CodeQL recheck, 2026-12-01

This synchronization combines published PR head `2254e834cd65b24bfce4c2a0b84d866e35a1f6dd` with upstream `main` `cf566d4941b059b03686370f7dc97a819865d2bc` in the existing isolated worktree. The four textual conflicts were the HTTP error catalog, query/error contracts and the two generated contract files. Both error-code families and the existing impact/Pipeline dispatch are preserved; generated files come from `scripts/generate_contracts.py`.

Upstream [#541](https://github.com/ThinkFlowLab/OpenDirector/pull/541) added keyframe references. A followed keyframe reached the impact edge builder but failed its narrower role enum. Before the correction, the followed-keyframe comparison and the real CLI-created project's HTTP impact query both failed with `ImpactDependency.role` validation errors. Saved references, resolved execution inputs and impact edges now share `ReferenceRole`. The regression also checks that moving a keyframe from 1,250 ms to 2,500 ms marks the adopted input stale, retains 1,250 ms in the accepted Job, and keeps pinned references out of the follow graph.

The [keyframe request](fixtures/generation-impact-keyframe-request.json) and [HTTP response](fixtures/generation-impact-keyframe-response.json) were captured from the corrected CLI/HTTP regression on December 1. The scenario imports two real 64×48 PNG files, creates two material nodes, then creates a video configuration with an ordinary reference and a keyframe at 1.25 seconds. The HTTP query returns 200, both source node identities, the `keyframe` role and confirmed inputs. It returns `no_result` because this scenario submits no generation. The capture exercises FastAPI's HTTP boundary through TestClient; it is not a browser recording or a real model run. Reproduce with `tests/python/providers/test_h3_keyframes.py::test_the_cli_creates_a_video_with_a_keyframe_at_its_time`; object UUIDs vary per run.

The #212 issue and #342 PR remain open on recheck; the #355 interface request still has no reply. No replacement workbench or duplicate storyboard audit was added. The branch continues to use `Refs #355`, with full continuation, workbench UI and creative-quality acceptance outside this query's scope.

#### Local validation

Environment: macOS, Python 3.12.10, pytest 9.2.0 and Node 24.22.1. Source files remained fixed during validation. The SHA-256 of `git diff origin/main -- . ':(exclude)docs/**'` is `4f0462a64653c800ac24add19538e82b222094c19e230dfb10e65f12612620e8`; the profile records the pre-merge HEAD because validation precedes the merge commit. Documentation and the captured fixtures were added afterward.

The initial complete CPU attempt was interrupted after three Agent timing tests failed with `AF_UNIX path too long`: `test_the_cli_reports_its_own_start_up_through_the_transport`, `test_a_clock_disagreement_is_dropped_instead_of_poisoning_the_turn`, and `test_start_up_is_counted_once_per_process`. That run reports 3 failed, 706 passed and 15 skipped; it is not successful validation. All ten timing tests then passed with a fresh short temporary directory before the complete rerun, without changing test assertions, timeouts or application code.

| Check | Observed result |
| --- | --- |
| Complete CPU suite with short isolated temporary directory and `OPENDIRECTOR_REAL_CLI=1` | 3,345 passed, 114 skipped, 1 dependency deprecation warning; 569.40 seconds |
| Complete layer inventory with execution required | 3,459 collected; 152/152 required representatives passed, 18 capabilities |
| Impact/query/keyframe regressions | 95 passed; 14.06 seconds |
| Complete frontend suite | 1,075 passed; 18.40 seconds |
| Real HTTP upload and desktop Host/proxy checks | 9 passed |
| Generated contracts and import boundaries | Passed; 4 import contracts kept |
| Locale check | 3,539 keys, 0 problems |
| Type checking and production build | Passed; existing large-chunk advisory remains |
| Browser locale and manifest inventories | Passed; 99 pages / 107 entries, without executing browser journeys |
| Whole-PR file static checks | Passed |

The complete-run log/profile paths are `test-results/impact-dec01-python-final.log` and `test-results/impact-dec01-python-final.json`; these are ignored local evidence. The 114 skips cover platform-specific Windows cases, unavailable native tools and opt-in Harness cases; the bundled OpenCode mock-model cases ran. The earlier November runs above remain historical evidence for their stated revisions. No live GPU/commercial provider or new workbench/browser-export acceptance is claimed.

```bash
impact_test_base=$(mktemp -d /tmp/od480.XXXXXX)
OPENDIRECTOR_REAL_CLI=1 PYTHONPATH=packages/core/src:apps/api/src:tests .venv/bin/python -m pytest tests -q -ra -m cpu --basetemp="$impact_test_base" --ci-profile=test-results/impact-dec01-python-final.json
.venv/bin/python scripts/ci/check_test_layers.py --profile test-results/impact-dec01-python-final.json --require-executed
node --test tests/web/assets/apiFileTransfer.test.ts apps/desktop/tests/host.test.mjs
```

#### CodeQL evidence and remaining limit

The [published-head CodeQL check](https://github.com/ThinkFlowLab/OpenDirector/runs/141295869413) on `2254e834` succeeds but retains one medium **File data in outbound network request** alert at `src/backend/api.ts:124`, with **12 source references** and no expanded trace details. Rechecking the alert API still returns HTTP 403; run `46246752908` has no downloadable artifact. There is no installed CodeQL CLI and no local CodeQL run. The twelve traces have not all been retrieved, tested or classified.

The inspected asset and voice paths remain intentional uploads. Bytes and filenames are request data, not destination selectors; the desktop proxy validates its owned Host/origin, isolates credentials and rejects redirects. The shared request helper, voice uploader and desktop proxy are identical to the target main; this PR's client delta adds the impact read method without changing `importBlob`. The nine fresh upload/proxy tests pass, with the upload cases using synthetic bytes over real loopback HTTP. They do not validate a real provider or every possible CodeQL source.

No actionable defect was confirmed in those inspected paths, so no routing change, suppression or alert dismissal was made. This bounded assessment is not a complete branch security audit or a claim that the alert is cleared. Any new pushed-head annotation must be inspected separately.

### Upstream source-reference integration, 2026-12-02

The published `bab61d0d246ec506af8e548d1ddf0dec01fba24a` still had 13 successful checks and no new review comments, but the next three upstream commits made the PR conflict again. `git merge-tree` reproduced conflicts in the HTTP error catalog and Agent gateway imports against main `6a68d74953bd20bff82395f1d3cadae5790d957b`.

The integration retains both `IMPACT_ERROR_EN` and upstream `ASSET_DOWNLOAD_ENGLISH`, and both `ContractError` handling and upstream bounded reference-ID parsing. It preserves the upstream exact pinned asset versions, asset-download and URL-import paths, and video-trim command. Contracts were regenerated and verified. Before this validation-record update, all 38 PR paths had the same added/removed content against the new base as the published PR had against its prior base. Of the 57 staged integration paths, 47 matched incoming main blobs exactly and ten shared paths combined the changes. No additional impact behavior or duplicate workbench was introduced. #212 and #342 remain open and retain their separate scopes.

#### Validation on the integrated source

Python 3.12.10 and pytest 9.1.1 use the committed Python requirements lock, including the upstream `yt-dlp` pin. Node is 24.22.1: the CPU/frontend checks used the existing x64 executable, while the build and desktop checks used the native arm64 executable matching the installed native dependencies.

| Check | Observed result |
| --- | --- |
| Complete CPU suite, `OPENDIRECTOR_REAL_CLI=1`, short isolated temporary directory | 3,415 passed, 114 skipped, 1 dependency deprecation warning; 716.41 seconds |
| Complete layer inventory with execution required | 3,529 collected; 152/152 required representatives passed, 18 capabilities |
| Complete frontend suite, including both real HTTP upload cases | 1,077 passed |
| Desktop Host/proxy suite | 7 passed |
| Generated contracts and import boundaries | Passed; 4 import contracts kept |
| Locale check | 3,548 keys, 0 problems |
| TypeScript and production build | Passed with matching arm64 Node/Rollup; existing large-chunk advisory remains |
| Browser locale and manifest inventories | Passed; 99 pages / 107 entries; no browser journeys executed locally |
| Committed chain and keyframe request/response pairs | Validated against current query/report contracts, including matching project and root identities |
| Static checks | Passed |

The first build attempt passed TypeScript but Vite could not load `@rollup/rollup-darwin-x64`: the older x64 Node path did not match the installed arm64 Rollup package. Using the already installed arm64 Node of the same version fixed the build without changing project source or dependency locks. The failed attempt remains in `test-results/impact-dec02-build.log`, and the successful build is in `test-results/impact-dec02-build-final.log`. An initial misspelled locale-inventory command was corrected to `npm run check:browser-locale`; that check then passed.

The CPU log/profile are `test-results/impact-dec02-python-final.log` and `test-results/impact-dec02-python-final.json`; the frontend log is `test-results/impact-dec02-frontend.log`. These are ignored local evidence. The SHA-256 of the source diff against the pinned base, excluding `docs/**`, is `102106e0e81d68de91bb0ec57ede5777241e5ec37a0c1015e86662f600044dc7`. It stayed fixed during validation; the profile records pre-merge HEAD `bab61d0d` because the merge is committed afterward. Documentation is checked separately.

The complete CPU run covers the shared impact/query, localization, gateway, CLI, exact-source, asset-download and link-import regressions. The 114 skips remain native/platform opt-ins and unavailable-tool cases. Bundled OpenCode uses a local mock model gateway. No live GPU/commercial provider, full native/platform matrix or new workbench/browser-export acceptance is claimed. Earlier validation entries belong to their stated revisions.

#### Published-head CodeQL recheck

The December 2 recheck of [CodeQL on `bab61d0d`](https://github.com/ThinkFlowLab/OpenDirector/runs/143011880756) retains one medium file-data transmission warning at `src/backend/api.ts:124`, with 11 source references. The full alert API still returns 403, the run has no SARIF artifact, and no CodeQL CLI is installed. The inspected request helper, voice uploader and desktop proxy have no PR delta against the new main; fresh upload/proxy tests pass. No new actionable defect was confirmed in these inspected paths, and no suppression or alert dismissal was made. The eleven individual traces remain unavailable, so this is not an exhaustive false-positive classification or a cleared alert. Inspect the next pushed-head result separately.

### Upstream worker isolation and CI shards, 2026-12-04

The isolated impact branch integrates upstream `main` at `42c5dc3926026384c13f7a6cc633792df44d079d`, starting from published head `562c264d82f543269f5b3728a46c2af4a48811e9`. Neither parent contains the two issue-87-only commits previously excluded from this work. This is a local integration; it does not change the published PR head or establish that remote CI has passed.

- Reuse [#648](https://github.com/ThinkFlowLab/OpenDirector/pull/648)'s private temporary, XDG and home directories for bundled OpenCode workers, including the watchdog path. The upstream implementation and tests are retained without a second isolation helper.
- Reuse [#692](https://github.com/ThinkFlowLab/OpenDirector/pull/692)'s `core`, `agent-cli` and `media` manifests, separate native OpenCode job and exact node-ID audit. Add only `test_generation_impact.py` and `test_generation_impact_queries.py` to the existing core manifest. Before these entries, the audit reported exactly 67 missing cases; afterward, collection has no missing or duplicate IDs.
- Resolve the HTTP/Agent localization conflicts by retaining both impact error handling and the upstream contract catalog. Keep both `version_required` and `impact_scope_exceeded`, and both `ReceiptQuery` and `GenerationImpactQuery`; regenerate the TypeScript and JSON contracts from the merged Python models.
- Retain the existing impact behavior and shared input-freezing path. The upstream Web Motion implementation, media thumbnail implementation, native runtime tests and release workflow match the incoming main blobs. No new workbench, worker isolation mechanism or CI workflow is introduced here.

同步保留了 #648 的 worker 隔离和 #692 的 CI 分片，仅将本 PR 的两个 impact 测试文件补入现有 core 清单。契约与错误处理保留双方能力；本地验证不代表远端 PR 的 CI 已通过，也不关闭完整 #355。

#### Validation environment and observed failures

Python is 3.12.10 with pytest 9.1.1; Node is the native arm64 24.22.1 executable, matching the installed frontend dependencies. Application dependencies were installed from the merged requirements and npm lockfiles. The first editable Python installation ran before conflict resolution and encountered conflict markers during its frontend build; after regenerating the contracts and completing `npm ci`, installation succeeded. This setup failure remains in the original log.

The first full shard run completed with one core and three media failures. The thumbnail failure was reproduced alone and its captured FFmpeg stderr reported `Unknown encoder 'libwebp'`. The Homebrew FFmpeg 8.1 build has no WebP encoder. A task-local installation of `imageio-ffmpeg==0.8.1` provides FFmpeg 9.0.2 with `libwebp` and `libx264`; putting only that binary first in the verification process's PATH makes the unchanged thumbnail test pass. The existing FFprobe remains 8.1. One subsequent media run rendered successfully but failed when the wave2/wave3 test looked for FFprobe next to the task-local FFmpeg; adding the companion symlink made that unchanged test pass. Both executable names are present in the final verification directory. No system FFmpeg replacement, application dependency change, assertion weakening or test skip was used.

All three media failures occurred before rendering: local Google Chrome did not emit a DevTools URL within the upstream startup deadline. Two failures also reproduced alone; a later diagnostic run passed without a source change. With `TMPDIR=/tmp`, all three passed together. These observations do not establish a deterministic Chrome root cause or prove that temporary-path length caused the failures. The core and media reruns use short temporary directories and run sequentially on this Mac; the already passing Agent/CLI shard is retained. CI runs shards on separate hosts. The browser sandbox and startup timeout remain unchanged.

#### Validation results on the integrated source

| Check | Observed result |
| --- | --- |
| Complete core CPU shard | 2,593 passed, 95 skipped; 317.53 seconds |
| Complete Agent/CLI CPU shard | 411 passed, 26 skipped; 231.68 seconds |
| Complete media CPU shard, final environment | 762 passed; 365.11 seconds |
| Exact collection/execution audit | 3,887 identities across all three shards, no missing or duplicate IDs; 152/152 required representatives passed, 18 capabilities |
| Dedicated real bundled OpenCode selection | 7 passed, 2 Windows-only skips, 39 deselected; includes both visual-input variants and the watchdog cleanup case |
| Complete frontend suite | 1,119 passed |
| Complete desktop suite | 13 passed, 1 opt-in packaged-host skip |
| Generated contracts and import boundaries | Passed; 4 import contracts kept |
| Locale check | 3,883 keys, 0 problems |
| Browser locale and manifest inventories | Passed; 101 pages / 111 manifest entries; inventory checks do not execute browser journeys |
| TypeScript and production build | Passed; existing large-chunk advisory remains |
| Committed chain and keyframe fixture pairs | Valid against current query/report contracts, with matching project and root identities |
| Whole-PR and complete integration static checks | Passed; 39 PR paths and 311 integration paths; hooks made no source changes |

The three CPU shards total 3,766 passed and 121 skipped. Skips cover unavailable native tools, opt-in runs and platform-specific cases; native OpenCode is exercised separately. The complete shard and native runs report the existing dependency deprecation warning. The second media run's sole failure (missing companion FFprobe) is preserved as `impact-dec04-media-retry1`; all three original Chrome failures and the wave2/wave3 case pass in the final complete media run.

The source-diff SHA-256 against the pinned main, excluding `docs/**`, is `7572ea69acb9191a35193327e3629efcc61cdaa7bdd94d01958aba9b99072d9a`; it stays fixed throughout the full-shard executions and subsequent verification. The dedicated native run precedes the two manifest entries; its runtime and test files are unchanged in the final tree. Profiles record the pre-merge HEAD because validation precedes the merge commit. The document and final staged tree are checked separately.

Initial failure logs/profiles retain the `impact-dec04-core` and `impact-dec04-media` names under ignored `test-results/`. Successful final runs use the `-final` suffix; Agent/CLI and native OpenCode evidence use `impact-dec04-agent-cli` and `impact-dec04-opencode`. The node-ID execution audit is `impact-dec04-execution-audit.log`. Reproduce shard selection from `scripts/ci/python_shards.json`, run each complete list with `-m cpu` and its own `--ci-profile`, then pass the complete collection profile and all three execution profiles to `scripts/ci/check_test_layers.py --require-executed`.

Bundled OpenCode uses the real local runtime with a mock model gateway. This run does not cover live commercial/GPU providers, the complete native/platform matrix, new workbench language-switch acceptance or the full browser gate. The Chrome startup observations remain a local reliability limitation; no new CodeQL scan or clearance is claimed. Earlier CodeQL access limits and validation records above retain their stated scope.

### Upstream precheck and reference limits, 2026-12-08

The integration starts from published head `3a336698bd31a97c9e9e459877c9288e1ea0b980` and incorporates main `4b78b977f42c6aae372f4f094b05917937af1b24`, preserving published history in the existing isolated worktree. Neither parent contains the two previously excluded issue-87-only commits. #212 and #342 remain open; the interface request on #355 still has no reply. This remains a read-only query contribution, not completion of #355.

The ten textual conflicts combine the impact query/error contracts with upstream precheck, model and localization changes. The shared input-freezing helper now runs inside upstream `_validate_spec_submission`, which serves both precheck and actual acceptance; the old acceptance block is not duplicated. Generated contracts come from the combined Python models.

Main removed the global 64-reference cap. A regression with 65 text references passes current submission validation but, before the correction, impact analysis reports `unresolved` / `unknown`. Removing the obsolete query guards yields `equal` / `reusable` while retaining the independent node, edge and evidence budgets. The initial regression draft used 65 images and failed the model's eight-image limit instead; that fixture was corrected before accepting the failing-before result. The HTTP/Agent/CLI equivalence test also failed after upstream service discovery stopped assuming an API endpoint; passing its explicit test-server `--url` restores the unchanged equivalence assertions.

The #648 worker isolation and #692 shard foundations remain upstream-owned. Main's #700 default-core discovery includes both impact modules automatically; #763 owns the per-shard representative checks and result-only aggregate. The manifest and Release checks workflow match main exactly. Local exact-ID comparison is supplementary evidence, not a new cross-job gate.

此次同步复用上游预检、worker 隔离和分片机制，修复合法大量参考被旧上限误判的问题，并为 CLI 测试显式指定模拟服务地址。查询仍只读，不执行续写、重做或自动采用，也不关闭完整 #355。

#### Validation environment and evidence

Python 3.12.10 / pytest 9.1.1 use the unchanged Python dependency lock; `pip check` passes. Native arm64 Node 24.22.1 uses the updated npm lock, and the bundled OpenCode version command returns 1.19.5. The verification PATH retains the previously documented task-local FFmpeg 9.0.2 with `libwebp` / `libx264` and FFprobe 8.1. Temporary directories are short and isolated, with `TMPDIR=/tmp`.

| Check | Observed result |
| --- | --- |
| Focused impact, query, acceptance, keyframe, precheck and shard-inventory cases | 152 passed |
| Complete core CPU shard | 2,967 passed, 97 skipped; 396.46 seconds |
| Complete Agent/CLI CPU shard | 508 passed, 26 skipped; 192.14 seconds |
| Complete media CPU shard with Chrome for Testing | 768 passed; 252.55 seconds |
| Actual collection/execution identity comparison | 4,366 identities, zero missing or duplicate IDs; 152/152 required representatives passed |
| Dedicated real bundled OpenCode selection | 7 passed, 2 Windows-only skips, 57 deselected |
| Complete frontend suite | 1,221 passed |
| Complete desktop suite | 13 passed, 2 opt-in packaged-host skips |
| Generated contracts and import boundaries | Passed; 4 import contracts kept |
| Locale check | 4,134 keys, zero problems |
| Browser inventories | 109 pages, 119 manifest entries; no browser journeys executed by these checks |
| TypeScript and production build | Passed; existing large-chunk advisory remains |
| Committed chain/keyframe fixtures and static checks | Both request/report pairs validate; 493 combined PR/integration paths pass static checks |

The successful CPU shards total 4,243 passed and 123 skipped. Native/platform opt-ins account for the skips; the dedicated bundled runtime run uses a mock model gateway. Each complete shard and the dedicated runtime run retain the existing dependency deprecation warning.

The first media attempt had 766 passed and two failures: `test_web_motion_headless_chrome_ffmpeg_render_mp4` timed out waiting for a DevTools URL, and `test_web_motion_headless_chrome_inspect_frames_reproduces_sb3_good_bad_and_stationary` returned `motion_inspect_timeout`. Both reproduced alone with installed Google Chrome 158.0.8127.108 (48.00 seconds). The same two tests passed with already installed Chrome for Testing 151.0.7922.34 (13.05 seconds); the final complete media shard uses that browser via `OPENDIRECTOR_CHROME_BIN`. Application code, assertions, deadlines and sandbox settings were unchanged, and the affected renderer/tests are identical to main. This comparison identifies a working verification environment, not the underlying cause of the installed-browser failure or its resolution.

The failed full attempt remains in `media.log` / `media.json`; the isolated browser comparison uses `chrome-installed` and `chrome-testing` logs/profiles. The successful full media run is `media-final.log` / `media-final.json`. Each successful shard passes its own `--verify-shard` audit. The separate local identity comparison checks the three actual collections against the complete inventory and verifies all representatives; it does not alter the upstream CI aggregate.

The source-diff SHA-256 against the pinned main, excluding `docs/**`, is `446a7d41ee31041e5a06ac4275fac300e3672130c7909008889632a577e7c705`. Profiles record the pre-merge HEAD because validation precedes the merge commit; the tested source stays fixed and documentation is checked separately. Local evidence names include `reference-red-text.log`, `focused-final.json`, `core.json`, `agent-cli.json`, `native.json`, and the media attempts. Earlier entries above belong to their stated revisions.

Reproduce with the merged dependency locks and the [current shard validation commands](validation.md#python-shard-registration): collect the complete CPU inventory, resolve each shard with `--list-shard`, execute every returned file with `-m cpu --ci-profile=...`, then validate each successful profile with `--verify-shard`. Compare the actual three profile node-ID multisets with the complete inventory before claiming exact identity coverage. Run bundled OpenCode separately with `OPENDIRECTOR_REAL_CLI=1` and `-k real_opencode` on `tests/python/agent/test_native_runtime.py tests/python/agent/test_agent_visual_gate.py`.

At this pre-publication validation, Release checks, CodeQL and DSH plugin checks have not run on the integration. No local full browser gate, complete native/platform matrix or live commercial/GPU provider acceptance is claimed. Existing fixtures use real project commands and files with model doubles, and still validate against the generated report contracts. The upload request helper, voice uploader and desktop proxy match the target main; local transport tests do not classify the unavailable complete CodeQL traces or clear the historical alert.

### One checked reader per query, 2026-12-09

[The current-head review](https://github.com/ThinkFlowLab/OpenDirector/pull/480#pullrequestreview-6259906392) identified repeated setup hidden behind per-asset availability caching. `reference_available(..., snapshot=...)` creates a snapshot reader for each distinct asset, resolving the directory and indexing every snapshot asset each time. The query now lazily creates one existing `snapshot_media_reader` and passes each asset through the existing `check_reference_media`. The reader stays local to that query; later queries create a fresh reader.

Reproduce with `pytest tests/python/creation/test_generation_impact_queries.py -k shares_one_reader -q`. The real-project fixture generates A → B → C and independent D with four different PNG outputs; A and B are also inputs to downstream jobs. Only model generation is doubled. The same regression runs through the application service, HTTP and Agent entry points.

| Entry | Reader constructions before correction | Reader constructions after correction |
| --- | --- | --- |
| Service | 4 per query | 1 per query |
| HTTP | 4 per query | 1 per query |
| Agent | 4 per query | 1 per query |

All three cases fail before the correction at `assert len(readers) == 1` with an actual value of 4, and pass afterward. Each subsequent query constructs its own reader. The first query still verifies all four files, unchanged signatures reuse the existing verification cache, replacing a file causes another byte check and an `unavailable` result, and deleting it remains `unavailable`. Persisted project state stays identical. This measures setup counts on the same workload; it does not claim a measured large-project latency improvement or skip byte verification.

本次修复复现了服务、HTTP、Agent 三个入口对四个不同素材重复创建读取器的问题，创建次数从每次查询四次降为一次。后续查询仍重新创建读取器，保留文件指纹、大小、文本有效性和缺失文件校验，不跨查询缓存项目快照。此处仅报告同一负载下的创建次数，不声称未经测量的大项目耗时改善。

The existing isolated branch incorporates main `6a4f157b7621f2a3aebd82bd748936c6a1492d9d` without conflicts. Its three new commits contain upstream documentation, website and Nightly fixture updates; the shared asset reader is unchanged. Before committing, 193 focused Python cases, 1,221 frontend cases and 13 desktop cases pass (two desktop opt-ins skipped). The complete core CPU shard passes 2,967 cases with 97 skips, no deselections and all 126 representatives; its profile contains 3,064 unique identities. Generated contracts, four import boundaries, 4,134 locale keys, TypeScript/build, both request/report fixture pairs and browser inventories also pass. Browser inventories are not journey execution. No new UI, provider execution or continuation acceptance is claimed.

Logs and profiles for this correction are in the task-local `/tmp/od480-dec09-ulpwqcag` directory: `reader-red.log`, `reader-green.log`, `focused.log` / `focused.json` and the named check logs. They record the pre-commit HEAD; the tested source-diff SHA-256 against the pinned main, excluding `docs/**`, is `edc455a6214baa939fb6ea7c597ebd29e00807c93b6901f88730e08db2543914`. Earlier evidence in this document remains attributed to its original revision. New-head hosted checks are required after publication.


### Review boundary corrections, 2026-12-10

The [latest review](https://github.com/ThinkFlowLab/OpenDirector/pull/480#issuecomment-7587740618) was checked after merging main `85221f62b060b94e1f063b4e37493cdc80a61335`. The six upstream commits merge without textual conflicts; their model/reference normalization, assistant and release changes remain upstream-owned. Generated contracts and the original 67 impact tests passed on that merge before the corrections below.

| Verified gap | Failing-before evidence | Correction |
| --- | --- | --- |
| Specific impact guidance was lost behind generic English codes | Two error-boundary cases and the English HTTP missing-root case failed | Match both code and the catalog's Chinese fallback; other uses of the generic codes retain their translations and status codes |
| Query-level availability was ignored | Synchronous and asynchronous query calls disagreed with HTTP/Agent frozen inputs | Forward explicit query availability, retaining constructor injection as the fallback |
| A default query probe had no release path | Success and catalog-error paths omitted probe closure | Close only the query-owned probe; injected probes remain caller-owned and queries never refresh the cache |
| Association and changed-field labels fell back to an unknown-code message | The schema-driven bilingual formatter test failed | Translate all three association codes and six allowlisted field paths in both locales |

The focused failing run had seven failures and four passes; the corrected selection has eleven passes. The frontend regression changed from one failure to three passes. Complete focused impact/localization execution has 96 passes; frontend has 1,227 passes, desktop has 13 passes and two opt-in skips, and locale verification has 4,143 keys with zero problems. Contract generation, four import boundaries, TypeScript/build and browser inventories pass. The inventories do not execute browser journeys.

Actual HTTP queries against an isolated persisted project preserve the same project snapshot and return `404 / missing_object` in both languages. A separate presentation-boundary check verifies the root-list guidance; it is not claimed as a malformed-query HTTP acceptance path:

| Boundary / code | zh-CN | en-US |
| --- | --- | --- |
| HTTP / `missing_object` | 生成配置不在当前工程中。 | The generation configuration is not in the current project. |
| Error presentation / `invalid_input` | 请提供 1 至 100 个不同的生成配置。 | Provide between 1 and 100 distinct generation configurations. |

The two semantic questions do not require algorithm changes. A four-node chain already propagates both pending and uncertain evidence transitively, including when spec storage order is reversed; only retained reason objects and `upstreamSpecIds` are direct. A timeline connection to a generation node remains source-association evidence while a material override supplies its output; a disconnected override asset does not become associated with the spec. The characterization tests and bilingual CLI/contract wording now make those boundaries explicit. The imported-override fixtures include their archive source so they also survive snapshot serialization and validation.

本次核实后修复了英文具体错误提示、查询级能力参数透传、临时探针释放和九项展示标签。`pending_upstream` 原本就会沿依赖链传播；时间线保留来源节点关联也不等于实时生成依赖。相应测试与双语说明已补齐，未引入工作台界面、自动执行或自动采用。上传传输测试仍属于先前明确要求的 CodeQL 调查范围；macOS socket 路径环境记录已移至 CI 失败文档。

Validation uses short temporary directories, Python 3.12, Node 24.22.1, the previously documented FFmpeg/FFprobe pair and Chrome for Testing 151. The prior installed Chrome 158 failure is not claimed resolved. Models remain doubled; live-provider, large-project latency and full continuation/recovery acceptance are outside this correction. Nonvisual query/error receipts and formatter output are the artifacts; no rendered workbench is claimed.

### Upstream refactor and impact checks, 2026-12-15

Base `2b521215bb937e99d86cc3e155edeb1aa8fddf95` moved the web client, application services and tests. The reproduction paths above follow the new layout. Earlier dated observations belong to their original revisions. Both impact test modules appear in `python scripts/ci/check_test_layers.py --list-shard core`. The existing Pipeline planner continues to own execution and assembly reuse.

The mechanical merge failed the local recipe and FastH3 checks. Candidate review identified a further failure for managed Breeze audio. Run the regression tests in the Python environment described above.

```sh
python -m pytest -q tests/python/creation/test_generation_impact_queries.py -k 'local_recipe or managed_breeze'
python -m pytest -q tests/python/creation/test_generation_impact.py -k native_h3
```

| Input or action | Before the fix | Observed after the fix |
| --- | --- | --- |
| Query a persisted adopted Job with the original local recipe | `changed / stale` | `equal / reusable` through HTTP and Agent with a model double |
| Query adopted Breeze TTS 2 audio with the original Metal or CUDA recipe | `changed / stale` because a fresh catalog omitted the deployment's voice rules | `equal / reusable` through HTTP and Agent. The generation service's catalog supplies `voiceLibrary` for both recipes |
| Switch recipes while keeping the configuration ID | The original recipe was already being compared against missing metadata | `changed / stale` |
| Fail recipe lookup or omit the engine registry for the adopted local configuration | The lookup was skipped | `unresolved / unknown` |
| Disable a FastH3 guide reference still named by the segment | `changed / stale` | `unresolved / unknown` with `input_unresolved` |
| Reverse source frames from `[0, 21]` to `[21, 0]` | The stored parameter order already affected the fingerprint | `changed / stale` at `spec.parameters`. The saved Job retains `[0, 21]` |

The model comparison uses the same public fields, effective rules and local engine metadata as acceptance. The FastH3 case uses a typed snapshot fixture and the native guide resolver. It exercises neither model inference nor guide extraction. Separate checks reused the Windows MOSS fixture with simulated ComfyUI HTTP for BF16 and recovered INT8 jobs. The current fingerprint matched the original in both. Additional adapter settings still yielded `unknown` with `execution_basis_incomplete`.

For a live read check, use the persisted four-configuration `saved` fixture in [test_generation_impact_queries.py](../../tests/python/creation/test_generation_impact_queries.py) and select B. Serve that isolated project with the application API and point Vite at the loopback server. Compare the browser client's `generationImpact([B])`, the CLI query over HTTP and the Agent query on the same snapshot. The image provider was a double. All three reports matched at cursor 31 with four reusable items and two dependencies. The project snapshot and the four initial provider calls stayed unchanged.

Chromium 151 passed the existing canvas locale check. A separate browser harness loaded the production client and formatter from Vite. The label switched between “Existing result can be reused” and “已有结果可复用”. A budget of three returned `422 / impact_scope_exceeded` in both locales. Using the project ID as the root returned `404 / missing_object` and the localized messages recorded above. There is no impact panel in this change.

本轮把查询适配到上游目录、引擎配方和 FastH3 原生导帧契约。对于 Breeze TTS 2，查询复用生成服务的模型目录，保留部署关联的音色库规则。Metal 和 CUDA 配方使用模拟部署和真实落盘的 WAV，HTTP 和 Agent 均正确判定未改动的结果可复用。浏览器客户端、CLI 和 Agent 读取同一个隔离工程，返回相同报告。验证使用模型替身和已有工程文件，未执行真实推理、分段续写、整片拼接或远端缓存恢复。

#### Local FFmpeg boundary

The first complete CPU attempt with FFmpeg 9.0.2 and FFprobe 8.1 failed both early-audio cases in [test_ffmpeg_frame_sync.py](../../tests/python/media_tools/test_ffmpeg_frame_sync.py). A clean export of the same upstream base reproduced both failures. The 24 video frames remained intact, but the padded MP4 and WebM durations measured 1.230658 s and 1.248 s against the 1 s target with a one-frame tolerance. [The upstream media job](https://github.com/ThinkFlowLab/OpenDirector/actions/runs/49503823051/job/152401037863) used FFmpeg and FFprobe 4.4.2 on Ubuntu. With a task-local FFmpeg 4.4.1 and the same FFprobe 8.1 on macOS, all seven frame-sync tests passed on both trees. The base durations were 1.020998 s and 1.008 s. The PR changes neither media processing nor these tests. The newer-FFmpeg duration discrepancy remains open.

The same FFmpeg 9.0.2 attempt also failed two native H3 upload cases on both the candidate and the exported base. FFmpeg rejected `-vsync` during guide extraction. The H3 and frame-sync modules passed together with 4.4.1 (35 tests). Application code and the media tests are unchanged for these upstream behaviors.

A fifth failure in that first run was the macOS storage fixture. The runtime filesystem had 3,774,095,360 bytes free and the test requires over 6 GiB. A dedicated temporary 6,400 MiB RAM volume provided the runtime directory. The test mounted its own separate 2 GiB APFS weight volume and all five local-model storage cases passed. The initial media shard also exposed a missing sibling `ffprobe` next to the temporary FFmpeg executable. Providing FFprobe 8.1 there restored the 1080p inspection test. These checks use the original test assertions and CI selections.

Only the storage module needs the separate runtime volume. Running the entire core shard on the temporary HFS+ volume also affected file-change and permission checks, so that experimental run was interrupted and excluded from the results. The local rerun uses the same core file list in four batches, with the CI, creation and remaining provider-related batches on the host APFS filesystem. Compare the combined test IDs and outcomes with the complete CPU inventory. The hosted workflow retains its normal three shards.

### Restored plain prompts, 2026-12-15

Reproduce the [review case](https://github.com/ThinkFlowLab/OpenDirector/pull/480#discussion_r4929966631) with the saved A → B → C and independent D fixture above. In Chromium 151, use the Vite canvas projection to save B twice, reopen the project and query B through the browser client. B originally had no `promptContent`. Each save wrote one text block.

| Event cursor | B's prompt | B and C before the fix | B and C after the fix |
| --- | --- | --- | --- |
| 27 | `Frame 1` | reusable, reusable | reusable, reusable |
| 28 | `Frame 1!` | stale, pending_upstream | stale, pending_upstream |
| 29, including reopen | `Frame 1` | stale, pending_upstream | reusable, reusable |

Before the fix, B's only remaining field path was `spec.promptContent`. At cursor 29 the corrected client, CLI over loopback HTTP and Agent reports agreed on four `equal / reusable` items, two dependencies and no reasons. B's two raw fingerprints still differed. Querying left the saved snapshot and four calls to the image provider double unchanged. This check covers canvas saves and query receipts. It uses no live inference or impact panel.

```sh
python -m pytest -q tests/python/creation/test_generation_impact*.py -k 'prompt or native_h3'
```

The expanded selection had 19 failures before the fix, nine on the first candidate and none after review (31 cases). It covers split text, whitespace, an empty prompt with a preset, changed parameters and a missing adopted file. For a source titled `A`, the canvas projects both orders of its reference token and a literal `@A` as `@A@A`. Moving the token still reports `spec.promptContent`.

The FastH3 tests compare complete inputs prepared from a 256 × 256 PNG with and without text blocks. A plain `A` with an ordinary image gets an extra `<Picture 1>` label, so reuse stays `stale`. A prompt that already contains the tag, dual frame anchors and a keyframe-only image produce identical requests and return `reusable`. An image used as both a keyframe and an ordinary reference still needs its ordinary tag. Typed cases also check the video soundtrack offset and the exclusion of controls, continuation sources and timeline guides from ordinary tags.

With the four-view image preset, 1,999 text blocks plus the preset fit the 2,000-part request limit. Starting with 2,000 blocks gives 2,001 after preparation. The provider input validator rejects that form and the query no longer reports it as reusable.

在 Chromium 中通过画布保存 B 的修改，再逐字恢复并重开工程。修复前仅剩的差异是 `spec.promptContent`，B 仍显示过期，C 仍等待上游。修复后两份原始指纹仍不同，浏览器客户端、CLI 与 Agent 均返回四个可复用结果。移动结构化引用，即使显示文本相同也仍会报告差异。验证使用落盘素材和模拟图片服务，未调用真实模型，也未验证工作台影响面板。

独立审查后补测了 FastH3 的实际请求准备和四视图预设的边界。已有标签、双帧锚点、仅作关键帧的图片，恢复纯文本后仍可复用。兼作普通参考的关键帧仍需检查标签。四视图预设另占一个文本块，1,999 块原文可以通过，2,000 块原文会超出上限。
