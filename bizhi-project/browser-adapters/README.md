# Browser observation adapters

The project requires the cloud computer browser only. Follow `AGENTS.md` and the
documented CUA browser APIs; never use the owner's local browser extension.

Read each function as text and pass it to the supported browser's read-only
`playwright.evaluate` API after verifying the selectors on the live page. These
functions do not log in, fetch hidden APIs, or inspect application state. The two
`*-metadata.js` adapters return visible item metadata and semantic DOM publication
metadata. Original-content collection has a separate permission-aware workflow.

Reload an already-open source once at the beginning of a new check, then verify
the source and its signed-in account. For Bilibili, retain the exact all-dynamics
URL. Scroll or paginate through the UI, examining the boundary after each action.

Bilibili text/repost cards do not necessarily expose their permalink in an anchor.
Open the visible date control for each such card, read the returned permalink and
displayed publication time, and record them in `permalinks` keyed by the observed
card index. Never invent a dynamic ID or derive an exact timestamp from a rounded
relative display time. Preserve a repost's own ID and event time independently.

Normalize a combined observation file with `tools/prepare_intake.py`. Include
`source_coverage` evidence per source. Only set `reached_boundary` when pagination
actually crossed the requested window boundary; metadata completeness is separate
from original-body availability.

## Authorized Zhihu originals

`zhihu-original.js` reads one fully opened answer or article. First confirm its
creator matches a resolved grant in `config/creator-permissions.json`. Inspect
the current DOM, open any normal full-text control, then invoke the adapter with
the exact existing canonical item URL. If the browser evaluates string source as
a script, append the JSON-encoded URL as an invocation argument to the stored
function expression; do not return the function object itself.

The adapter preserves original paragraphs, emphasis, quotations, tables, images,
formula image attributes, and actual reference links. It removes site controls,
tracking attributes, automatic term-search links, and reference-card engagement
counters. It reports collapsed content and unsupported embedded media instead of
silently declaring them complete. It reads no scripts or hidden application data.

Save observations outside the published directories. Use `tools/prepare_originals.py`
to match existing item and creator identities, check the current grant, normalize
HTML through the existing validator, and prepare supplement batches. The helper
does not collect, ingest, publish, or change the discovery collection.

## Authorized Bilibili video originals

`bilibili-original.js` reads one already indexed video page. Confirm that its
rendered author UID matches the existing item and a resolved grant in
`config/creator-permissions.json`. Open any normal description expansion control
before collecting the original. Pass the existing canonical video URL so the
adapter can verify that the expected BV identifier is actually rendered.

The file contains a function expression. When using the browser's string-source
evaluation API, invoke that expression explicitly with a JSON-encoded argument:

```js
const observation = await tab.playwright.evaluate(
  source + "(" + JSON.stringify(url) + ")"
);
```

Here `source` is the complete adapter file text and `url` is the existing item's
canonical URL. Do not use `evaluate(source, url)` for this string-source form:
evaluating the stored expression alone returns a function rather than collecting
the page. Do not interpolate an unescaped URL into JavaScript source.

Video, dynamic, and discussion adapters check both the expected and rendered
HTTPS host and full item path. A matching BV or numeric ID on a different host,
path, protocol, or nonstandard port is not the requested source. Dynamic
identities may match between `t.bilibili.com/<id>` and the corresponding
`www.bilibili.com/opus/<id>` page.

The adapter reads the original video description, exact displayed publication
time, author UID, and description images. It deliberately does not inspect any
comment section. Use the separate discussion collector only when the current
per-author policy requests it. It does not fetch hidden APIs, read application
internals, or download video files. Preserve an explicit empty-description observation instead of inventing
replacement text. Collection must distinguish an initial loading placeholder from
a loaded page whose description container is explicitly hidden and empty.

Creator-body grants cover only their stated scope. When the exact creator's
current registry grant explicitly includes `rendered_dynamic`, it also permits
the third-party content displayed inside that creator's dynamic, including a
quoted repost, within the recorded body/image scope. Otherwise retain only the
authorized creator content and leave excluded material partial. Separate December 2 grants
permit all commenters in exactly five creators' discussions; match that grant
and the configured full/selected mode before using the discussion collector.
Historical `data/pending-comment-evidence.json` is evidence of the older partial
capture, not proof of current discussion completeness. New full observations
replace matching partial material through the regular merge/history path.

## Authorized Bilibili dynamic originals

`bilibili-dynamic-original.js` reads the inspected full Opus page for an already
indexed dynamic. Its `.opus-module-content`, title, author-name, and publication
label selectors were observed on November 30, 2026 for PiKaChu345 and the creator
with UID 2061331764. Recheck the live DOM before reuse. Pass the exact existing
canonical dynamic URL using the function-expression invocation described above;
the adapter verifies the current page has the same dynamic ID.

The adapter deliberately returns `body_complete: false`, a null
`author_profile_observed`, and an empty `images` array. Close gallery overlays,
verify the full original body is visible, click the author profile and record the
observed UID URL, then record that review in the saved observation. Only after
review may the operator set `body_complete` true. The observed 729-character
PiKaChu345 body matched the full content text without gallery control labels.
That review does not establish a universal completeness detector.

`image_candidates` contains unique visible content-image URLs as candidates only;
hidden thumbnails and duplicate URLs are excluded. Open each intended image in
the ordinary enlarged viewer and manually select the actual displayed URL into
`images`, preserving its source link. Keep an observed resize suffix when present;
do not invent a bare original URL. The two image URLs used in the first collection
were confirmed in the enlarged viewer and retain their observed `@1052w` suffix.

Use `tools/prepare_originals.py` on the reviewed evidence. It keeps the existing
publication timestamps instead of replacing them with the minute-only label,
checks the current registry, and prepares a supplement without collecting or
publishing. Reposts require explicit assembly of the observed caption, authorized
quoted content, references, and `related_item_id` when the quoted item is indexed.
Use the registry's explicit `rendered_dynamic` scope when it covers the rendered
third-party body and images; do not infer that scope from a creator-only grant.
No universal repost selector was established; do not fabricate one.

## Authorized discussions

The owner's December 3 priority is fast updates with best-effort comments.
Exhaustive reading and verification are not required. Use ordinary visible
expansion/pagination controls directly; if an operation or verification becomes
problematic, stop that discussion and publish the valid work already available.
Do not retry, reconcile counts, or clear old comment gaps automatically. The
evidence and completeness rules below describe honest saved data, not a duty to
obtain every comment before publication.

Check `comment_policy` by exact creator UID before opening comments. Do not scan
the other creators. Reuse `bilibili-comments.js` on an inspected video or Opus page.
Before expanding any reply controls, verify that every loaded floor is still in
its initial preview state. Activate the comment region once with an ordinary
cloud-browser scroll, inspect that UI, then use one bounded initial readiness
wait before the first snapshot:

```js
const initial = {url: canonicalUrl, item_id: stableItemId, preview_phase: "initial"};
const evaluateComments = (options) => tab.playwright.evaluate(
  source + "(" + JSON.stringify(options) + ")");
const probe = await evaluateComments({...initial, readiness_only: true});
let observation;
if (probe.error) {
  observation = probe;
} else {
  let waitError = "";
  if (!probe.ready) {
    try {
      await tab.playwright.locator(probe.wait_selector).first()
        .waitFor({state: "visible", timeout: 10000});
    } catch (error) {
      waitError = String(error);
    }
  }
  observation = await evaluateComments({...initial,
    ...(waitError ? {initial_readiness_error: waitError} : {})});
}
```

Here `source` is the adapter's complete function-expression text. The readiness
probe is read-only and is not an ingestible snapshot. Its selector waits for a
mounted comment with rendered author/content, an explicit terminal marker, or
source error UI; a bare `bili-comments` host is insufficient. The collector
distinguishes a missing component, an unmounted shadow root, loading content,
explicit source errors/blocks, and a verified empty discussion. Empty success
requires both the visible terminal marker and an exact zero count. A remaining
incomplete snapshot after the single wait stops the item. Do not reload, expand,
repeat the wait, or schedule another attempt after a timeout or other problem.
The ordinary activation plus this bounded wait belong to the first load, before
any acquisition is declared failed. A visible block should stop immediately.

An error observation carries `item_id`, the actual `observed_at`, `error_code`,
`attempt_status`, and readiness diagnostics; it has no synthetic `threads` or
completeness flags. The timeout path records evidence without acquiring comments,
even if content arrives just after the timeout. Preserve that failure and move
on. If the browser itself cannot evaluate, save the requested item ID/URL, actual
failure time, and exact operation error as an attempt observation outside the page.
Never invent an observation timestamp for an older unlabelled error.

Normalize and ingest a valid initial snapshot before collecting an expanded one.
Then use `preview_phase: "expanded"` for subsequent snapshots. The existing
normalizer matches platform IDs or unique prior author/content/floor identities,
and the merge preserves earlier `is_default_preview: true` evidence even when an
expanded snapshot marks that reply false. Do not copy flags by DOM position.

An omitted or unrecognized phase is `unknown`; both `unknown` and `expanded`
mark newly observed replies false. A mixed page containing any previously
expanded floor is not an `initial` snapshot. The obsolete
`expanded_root_indices` argument produces a diagnostic and forces `unknown`,
even if a phase is also supplied. It never proves preview membership. The
adapter does not automatically set `default_preview_complete` or
`creator_scan_complete`. A single initial snapshot only proves the preview
replies it actually contains, not completion of every floor in the discussion.

The collector only reads rendered DOM and open shadow roots. It preserves full
comment text, emoji labels, usernames/UIDs, source time labels, available comment
IDs, and loaded replies. When no source ID is exposed, leave it null: the
normalizer derives a clearly labelled `dom-sha256` identity and reuses a unique
prior observation by author/content/floor context. Never fabricate a platform
rpid. Preserve displayed time precision instead of making up seconds.

Before any video inspection, confirm actual playback is paused. Disable the
ordinary automatic-start control when available, and recheck after navigation.
The observed comments load when their section enters view: moving roughly one
viewport is usually enough. Jumping two viewports can skip the loading trigger.
Use the single bounded readiness step above, then inspect root and reply
continuation UI. A heading alone does not prove that comments have loaded.

For full mode, preserve acquired roots and replies without editorial filtering.
Untraversed pages or a displayed count discrepancy may remain partial; stop at
a problem instead of investigating it. Automatic `replies_complete` is limited to an explicit initial
snapshot with a terminal root marker and no reply continuation controls;
expanded or unknown snapshots need separately verified traversal evidence.
For selected mode, capture the default replies before expansion.
Mark them `is_default_preview: true`, then preserve them when collecting expanded
pages. Use explicit semantic `selection` decisions on roots and expanded replies.
Only meaningful floors with verified uploader participation are retained. A
root-list terminal marker does not prove that uploader replies hidden in unopened
branches were checked: record `creator_scan_complete` separately. Also record
`default_preview_complete`, `root_scan_complete`, and `replies_complete` honestly.

The collector retains non-emoji comment attachments from the observed picture
renderer and rich-text images in node `images`. It keeps the actual displayed
URL, including any resize suffix, without guessing an original URL. Missing URLs,
unresolved picture containers, and unsupported audio/video are recorded as an
`acquisition.omitted_media` list. Inspect such entries in the ordinary source UI;
a nonempty list forces partial coverage. Never call a text-only copy complete
when source media is missing.

Prepare the observed batch with `tools/prepare_comments.py`, inspect its report,
and ingest the generated source batch. Raw observations and browser diagnostics
stay outside published directories. Supplement runs do not alter Tide or prove
coverage of the following feed's ten-day discovery window. The normalizer keeps
failed/blocked observations as attempt-only patches, preserving prior comment
content, coverage, and status. It writes separate `-failed`/`-blocked` batches
with their own observed-time bounds so they do not become successful source
checks. Empty observations without explicit zero/terminal evidence also remain
failed attempts. A failure must not contain acquired threads; save any valid
earlier snapshot separately before recording the later problem.

## GalAster interpretation

After a complete original is acquired, inspect plan/status for its review task.
Read the actual full body and relevant images/references, then write the main
claim, its reasoning, and concrete strengths/limits in `summary`, `interpretation`,
and `critique`. Attribute unverified claims to the author. Use checked primary
references when adding technical or factual corrections. Keep AI output separate
from source text and do not treat a title or preview as the complete original.

Bind the draft to `bizhiproof.policies.review_input_hash(item)` for the exact
revision that was read. `tools/prepare_ai_reviews.py` validates this fingerprint
and prepares an AI-only supplement. It does not invoke a model, browse, or mark a
source check. Reuse a current review for an unchanged fingerprint; changed source
text, title/question, images, or references require a fresh review. Check the
review queue before launch and do not silently omit a required review for an
available complete original.
