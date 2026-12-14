# Collection contract

- Use official Bilibili player embeds only. Do not download, transcode, or upload
  video files. Request `danmaku=0` and `autoplay=0` by default. Verify the actual
  provider control before reporting danmaku as off; the external player can
  disregard the parameter. A load event is not proof of successful playback.
- Use only the cloud computer browser through the documented CUA APIs for source
  discovery and reader verification. The owner explicitly prohibited using their
  computer's browser on December 3, 2026. Do not inspect, claim, navigate, or control
  local browser-extension tabs for this project. Select the cloud browser ID `cdp`
  directly; do not probe the local browser as a fallback. If cloud access is blocked,
  record the exact blocker and use the documented cloud handoff when required.
  Do not export cookies, inspect browser profiles, solve unapproved challenges,
  or create a background login workaround.
- Close finished cloud-browser project tabs as normal work, after their evidence
  is saved at phase boundaries and before ending. Close extracted source pages,
  duplicates, completed inspection pages and incidental navigation tabs. Keep
  active authentication or unsaved-work handoffs and the most useful result tab.
  Do not close unrelated or unknown tabs, reopen saved pages just for cleanup,
  ask again for routine cleanup, or create a scheduled cleanup task.
- The Bilibili source is exactly `https://t.bilibili.com/?tab=all`. Follow all
  current followed creators; do not freeze the initial following list or add a
  locale path.
- Follow GalAster answers, and he-luo-wu answers plus articles. Do not broaden the
  Zhihu watchlist to the account's entire following list.
- Start with a ten-day discovery window. Record the actual observed boundary;
  one feed page does not establish full window coverage.
- Keep new IDs, edits, missing components, and new discussions distinct. Never
  count an earlier summary as a complete original body.
- Use user-provided or authorized full text and media for republication. Preserve
  original paragraphs, quotes, images, reference URLs, author identity, question
  title, and displayed publication/edit times. Leave unavailable fields missing.
- Apply creator-body grants by resolved platform and creator ID. The owner's
  December 6 clarification covers all content rendered inside public Bilibili
  dynamics posted by a permitted creator, including third-party reposts and
  quotations, attached images, and visible link-card content. Cite that creator's
  existing grant and retain the dynamic's own author, ID and publication time;
  preserve the quoted creator attribution and actual observed reference links.
  Do not omit these embedded parts solely because another creator authored them.
  The clarification does not recursively acquire linked course pages or change
  the official-player-only video policy. See scope.dynamic_repost_scope and
  clarification dynamic-content-20261206 in config/creator-permissions.json.
  The separately recorded December 2 all-comment grants cover every commenter under
  exactly five verified Bilibili creators. Follow `comment_policy` in sources:
  UIDs 27336544, 1625306005, and 44549995 use full discussions; UIDs 180947374 and
  2061331764 use selected meaningful uploader-participating floors. Every other
  creator's comments are not requested; do not inspect them. Match by UID.
  Each protected import cites its exact body, comment, or analysis grant in
  `reuse.source` with `reuse.basis: permission`. Other third-party imports outside
  the explicit dynamic scope need their own applicable permission. Existing
  publication and video policies remain in force.
- Comment acquisition is best-effort under the owner's December 3 instruction.
  Fast discovery and publication take priority over discussion completeness.
  Activate the comment region once and allow one bounded initial readiness wait
  (at most ten seconds) for actual comment content or an explicit empty/error
  state before taking the initial preview snapshot. A bare lazy-load host does
  not establish readiness. This normal first-load wait is not a retry.
  Use visible expansion and pagination controls directly when they work normally.
  Do not require exhaustive reading, traversal to the end, count reconciliation,
  or a complete uploader-participation scan. At the first loading, identity,
  pagination, or verification problem, stop that item's comment work and move on;
  do not retry, investigate, or postpone publication to resolve it. Preserve
  already acquired valid material and its honest partial status. Saved comment
  gaps are not an automatic backlog to resume without a specific user request.
- Full-scope presentation retains the acquired comments, names, displayed times,
  media, and reply relationships. Selected discussions retain substantive floors with
  verified uploader participation, their complete parent context, and every
  default preview reply in those retained floors. Apply editorial decisions to
  expanded replies semantically, not with length or keyword filters. Preserve
  source traversal, uploader-participation verification, default-preview capture,
  and intentional selection as separate facts. Do not equate a root-list end
  marker with complete expanded replies or complete uploader-participation checks.
- After acquiring or changing a complete GalAster original, prepare a specific
  AI Review with summary, interpretation, and critique before launch. Bind the
  review to the exact original fingerprint; refresh a stale review. Distinguish
  source claims, independent evidence, and analysis. Use substantive primary
  references where needed. AI-only work is not a source check or new discovery.
- Before inspecting any video page or leaving its player, confirm it is paused.
  Keep automatic playback disabled in the inspection browser when available;
  recheck actual playback after navigation. Do not let comment traversal trigger
  continuous playback or count a paused frame as a playback test.
- Do not create scheduled tasks unless the owner asks for a schedule.

## Requested window and observed coverage

Keep the frozen requested cutoff in the workflow plan and acquisition notes.
Source coverage records the interval actually observed: use the top-of-list
snapshot time for coverage.window_end when the observed listing supports it,
and retain the actual run and per-item observation times. Do not replace that
endpoint with an earlier planning timestamp. A bounded feed may cover slightly
more than the requested ten days; it must not claim unobserved later coverage.

The December 5 feed initially encoded the frozen cutoff as the observed end,
which conservatively marked all four checked sources partial. The correction
reused saved source evidence, preserved the original collection and all item
IDs, and did not perform or claim another source check.
