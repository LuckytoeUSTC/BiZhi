# December 25 collection debugging

Evidence: data/workflow/evidence/feed-20261225T040006Z-b7c32a19/diagnostics.json.

- Dynamic permalinks on t.bilibili.com can render the older .bili-dyn-content
  layout, not the .opus-module-content layout. Inspect the actual DOM first;
  collect visible rich text, title, and in-card quote attribution, and do not
  mistake a linked video cover for an attached gallery. A repost is identified
  by its own date-control permalink.
- Comments: initial readiness probes must be followed by the existing bounded
  wait if needed. A mounted host or an empty shadow root is not readiness.
  Preserve initial preview threads, including partial coverage. Seven dynamic
  snapshots and two video snapshots were acquired; one video readiness wait
  timed out. Do not reopen that failed discussion automatically.
- Galleries: the viewer initially retains an empty image or the prior image
  when a thumbnail changes. Wait for a visible viewer image with the exact
  filename observed in the clicked thumbnail and a nonzero natural width.
  Preserve the actual displayed URL, including its resize suffix. Verified
  one single-image dynamic and all four images in a multi-image dynamic.
  Ignore hidden duplicate track thumbnails when counting images.
- Video descriptions: the first ready heading can coexist with document
  readyState=interactive. A blank description is confirmed only after the
  adapter reports complete document readiness, an existing hidden description
  container and an explicitly empty value. Retain the confirmed observation,
  not a newer but less conclusive snapshot. Do not invent description text.
- Zhihu: whole-page snapshots/evaluations on three answer pages timed out on
  the first pass. For the bounded recovery, visit the exact same original,
  inspect the rendered page before deciding whether there is an expansion
  control, and use the original adapter with a 20-second evaluation budget.
  All three succeeded, with no collapsed or omitted original content. This
  establishes a recoverable browser timing issue, not a source-site denial.
- Keep comment failures separate from source-window coverage. Do not silently
  mark a partial root/reply list complete. Close completed project tabs and
  leave unrelated tabs untouched.

- Aggregate Tide coverage is conservative: each source run reports complete
  traversal, but prepare_intake computed each window start independently from
  the observation time. The later Zhihu snapshots therefore start about five
  minutes later than the earliest Bilibili window. The reader correctly marks
  this combination partial even though physical traversal crossed the frozen
  boundary. Future runs should pass one observed, frozen shared window-start
  to the normalizer, preserving actual per-source observation/end times and
  testing the aggregate coverage rule. Do not alter timestamps or republish
  a finished run just to change that badge.

December 26 follow-up: prepare_intake.py now accepts an explicit
--window-start timezone-aware cutoff. Freeze this once with the workflow
start, use it on every source listing, and retain individual observation
times. Regression coverage verifies that an item between the common cutoff
and a later source's rolling cutoff is retained. The December 26 intake
was checked against the new converter for exact item-list equivalence.

December 27 follow-up: the listing adapter indexes .bili-dyn-item__main,
not .bili-dyn-item. Empty placeholder elements can shift the outer-card
index; use the exact adapter selector when opening date controls. A batch
of opened tabs may appear out of click order. Verify observed permalinks
as a set against the previously verified continuous listing sequence rather
than assuming browser-tab enumeration order. Treat repost cards containing
video URLs as dynamics and verify the date-control permalink, not the
embedded video's ID. The five such historical reposts were verified in a
second bounded pass. All eight gallery images were confirmed in the enlarged
viewer with matching filenames and nonzero dimensions.
