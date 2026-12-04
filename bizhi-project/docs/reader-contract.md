# Reader contract

- Use a dark, minimal interface with English controls. Preserve source author
  names, titles, and bodies in their original language.
- Keep the two-level source directory fully expanded: `BiliBili` and `Zhihu`,
  each with its letter tile and indented author names with parenthesized counts.
- Hide authors whose count is zero in the current Tide/Stream mode. Preserve the
  full internal author inventory so historical authors reappear in Stream. If a
  mode switch hides the selected author, return to that platform's combined view.
- Selecting a platform combines its authors; selecting an author narrows the
  adjacent `Timeline`. Mix content types in chronological order.
- Only Timeline entries have a tiny outlined monospace type label before the
  title: `Post` for text/image/repost content, `Video`, `Answer`, or `Article`.
- Place the mode switch, update time prefixed by `Last update: `, and a subtle
  outlined text-only `Clean` button in one footer spanning the directory and
  timeline. A solid freshness dot fills the existing line box as much as possible
  without enlarging it (currently 19px in a 19.6px line). It sits immediately
  before `Last update:`; follow the prefix with English elapsed time and the
  `Asia/Shanghai` month-day and time through seconds, omitting the year only in
  this displayed footer. Keep full internal ISO timestamps. Use actual source
  acquisition/check times, never publication receipts or AI-only review runs.
  Hide the dot and update text when no valid source-check time exists.
- Double-click `Clean` to empty the entire browser-visible Tide across all
  platforms and authors, regardless of the current filter. Retain every Stream
  record and the current Tide/Stream mode. This is a local display operation;
  never delete or modify canonical items, collection membership, or feed data.
  Persist its marker in the current browser's `localStorage`, restore it after
  reload/reopen, and synchronize changes among tabs for the same reader.
- While Clean is active, strike through the entire update text: `Last update:`,
  its relative age, and its numeric timestamp. Keep the current source time and
  normal age calculation. Remove that strikeout and release the local Tide mask
  only when loaded publication data contains a valid discovery collection newer
  than the batch recorded by Clean, from a later chat `feed`. It needs at least
  one real source run with `complete` or `partial` status; AI-only activity does
  not qualify. Complete coverage of every source is not required. An empty
  successful discovery can qualify; an all-failed/blocked attempt cannot.
  Retrying the cleaned batch cannot release it, and a later failed attempt must
  not reactivate a released Clean marker. Supplements, AI-only work, builds,
  code publications, and publication receipts never release Clean, even when
  timestamps change.
- Freshness uses `just now`, whole minutes/hours/days/weeks, then exactly
  `more than 1 month` at 30 days. Clamp future timestamps to zero age. Interpolate
  the supplied warm-to-cool color band continuously through positions 0, .05,
  .13, .50, and 1 at ages 0, 1 hour, 1 day, 7 days, and 30 days, respectively.
  Recompute only the footer age while open and on visibility resume; do not
  rerender playback or refetch data. Preserve the Clean strikeout on every tick.
  Let the footer wrap without clipping its text.
- The switch defaults off: `Tide` shows newly discovered IDs in the latest
  collection batch unless the browser's Clean marker hides them. Tide may be
  empty; never substitute an older nonempty batch. Switch on: `Stream` shows all
  records. These are not unread flags; opening entries does not clear Tide.
  Cleaning or loading published data preserves the current mode. Hide authors
  with zero entries in the resulting view, including a locally emptied Tide.
- Do not display branding, slogans, guides, search, source-navigation links,
  provenance panels, status badges, type labels outside Timeline, extra colored
  dots, or supplement instructions.
  Keep necessary internal completeness and coverage evidence in the ledger.
- Display only `Unaccessible` centered in an unavailable body region. Do not
  mark a missing or partial body complete to make the interface look finished.
- Preserve actual references inside permitted original content, but omit the
  app's separate open-source/profile/question navigation links.
- Put discussions at the end of the reading pane, separated by fine rules and
  centered `Reviews`. Show names, times, and reply relationships. Use matching
  `AI Review` separation after GalAster originals with Summary, Interpretation,
  and Critique. Preserve clear AI attribution and usable review references.
  Valid partially acquired comments may be shown; keep missing-data explanations
  in state and conversation. Hide stale AI analysis until it has been refreshed.
- Do not translate, mask, or inject controls into the cross-origin official
  player. Its own native interface remains controlled by Bilibili.

