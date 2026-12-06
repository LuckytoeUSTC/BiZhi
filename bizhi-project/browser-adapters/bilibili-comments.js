(function collectBilibiliComments(options) {
  const expected = new URL(options.url);
  const current = new URL(location.href);
  const observedAt = new Date().toISOString();
  const adapterVersion = 'bilibili-comments-dom-v4';
  const identity = (url) => {
    if (url.protocol !== 'https:' || url.username || url.password || url.port) return null;
    if (url.hostname === 'www.bilibili.com') {
      const video = url.pathname.match(/^\/video\/(BV[0-9A-Za-z]{10})\/?$/)?.[1];
      if (video) return 'video:' + video;
      const dynamic = url.pathname.match(/^\/opus\/(\d+)\/?$/)?.[1];
      if (dynamic) return 'dynamic:' + dynamic;
    }
    if (url.hostname === 't.bilibili.com') {
      const dynamic = url.pathname.match(/^\/(\d+)\/?$/)?.[1];
      if (dynamic) return 'dynamic:' + dynamic;
    }
    return null;
  };
  const legacyIndices = Object.prototype.hasOwnProperty.call(options, 'expanded_root_indices');
  const previewPhase = !legacyIndices && ['initial', 'expanded'].includes(options.preview_phase)
    ? options.preview_phase : 'unknown';
  const base = {adapter_version: adapterVersion, item_id: options.item_id || (identity(expected) && 'bilibili:' + identity(expected)),
    url: options.url, observed_at: observedAt};
  const failure = (code, message, readiness, status = 'failed') => ({...base,
    capture_kind: 'failure', attempt_status: status, error_code: code, error: message,
    diagnostics: {preview_phase: previewPhase, observed_url: current.origin + current.pathname, readiness}});
  if (!identity(expected) || identity(expected) !== identity(current)) {
    return failure('item_identity_mismatch', 'The rendered page does not match the requested item.', {state: 'identity_mismatch'});
  }
  const visible = (node) => !!node && node.getClientRects().length > 0
    && getComputedStyle(node).display !== 'none'
    && getComputedStyle(node).visibility !== 'hidden';
  const host = document.querySelector('bili-comments');
  const root = host?.shadowRoot;
  const elements = [...(root?.querySelectorAll('bili-comment-thread-renderer') || [])];
  const header = root?.querySelector('bili-comments-header-renderer')?.shadowRoot;
  const countText = header?.querySelector('#count')?.innerText?.trim() || '';
  const total = /^\d+$/.test(countText) ? Number(countText) : null;
  const end = root?.querySelector('#end');
  const endText = visible(end) ? end.innerText.trim() : '';
  const terminalPattern = '\u6ca1\u6709\u66f4\u591a\u8bc4\u8bba';
  const blockedPattern = /captcha|verification required|login required|access denied|\u9a8c\u8bc1\u7801|\u5b89\u5168\u9a8c\u8bc1|\u8bf7\u5148\u767b\u5f55|\u6682\u65f6\u65e0\u6cd5\u8bbf\u95ee/i;
  const errorPattern = /load(?:ing)? failed|network error|try again|\u52a0\u8f7d\u5931\u8d25|\u7f51\u7edc\u9519\u8bef|\u8bf7\u7a0d\u540e\u91cd\u8bd5/i;
  const terminal = endText.includes(terminalPattern);
  const problemNodes = [end, root?.querySelector('#error'), ...(root?.querySelectorAll('[role="alert"]') || [])];
  const pageBlock = [...document.querySelectorAll('[role="alert"]')].filter(visible)
    .map((node) => node.innerText?.trim() || '').find((value) => blockedPattern.test(value)) || '';
  const problemText = problemNodes.filter(visible).map((node) => node.innerText?.trim() || '')
    .find((value) => blockedPattern.test(value) || errorPattern.test(value)) || pageBlock;
  const mountedComments = elements.flatMap((element) => {
    const shadow = element.shadowRoot;
    return [shadow?.querySelector('bili-comment-renderer'),
      ...(shadow?.querySelector('bili-comment-replies-renderer')?.shadowRoot?.querySelectorAll('bili-comment-reply-renderer') || [])];
  });
  const incompleteNodes = mountedComments.filter((element) => {
    const shadow = element?.shadowRoot;
    const name = shadow?.querySelector('bili-comment-user-info')?.shadowRoot?.querySelector('#user-name a');
    const content = shadow?.querySelector('bili-rich-text')?.shadowRoot?.querySelector('#contents');
    const pictures = shadow?.querySelector('bili-comment-pictures-renderer')?.shadowRoot?.querySelectorAll('#content img') || [];
    const readableContent = content?.textContent?.trim() || content?.querySelectorAll('img').length;
    return !name?.innerText?.trim() || (!readableContent && !pictures.length);
  }).length;
  const empty = total === 0 && terminal && !elements.length;
  const state = problemText ? (blockedPattern.test(problemText) ? 'blocked' : 'error')
    : !host ? 'missing_component' : !root ? 'missing_shadow_root'
      : empty ? 'empty' : elements.length && !incompleteNodes ? 'ready' : 'loading';
  const readiness = {state, host_present: !!host, shadow_root_present: !!root,
    loaded_root_count: elements.length, incomplete_node_count: incompleteNodes,
    total_display: countText, end_text: endText, problem_text: problemText};
  const waitSelector = 'bili-comments bili-comment-renderer:has(bili-comment-user-info #user-name a:not(:empty))'
    + ':has(bili-rich-text #contents:not(:empty), bili-comment-pictures-renderer #content img):visible, '
    + 'bili-comments #end:text-matches("' + terminalPattern + '"):visible, '
    + 'bili-comments #error:not(:empty):visible, bili-comments [role="alert"]:not(:empty):visible';
  if (state === 'blocked' || state === 'error') {
    return failure(state === 'blocked' ? 'comment_access_blocked' : 'comment_source_error', problemText,
      readiness, state === 'blocked' ? 'blocked' : 'failed');
  }
  if (options.initial_readiness_error) {
    const message = String(options.initial_readiness_error);
    return failure(/timeout|timed out/i.test(message) ? 'initial_readiness_timeout' : 'initial_readiness_wait_failed', message, readiness);
  }
  if (options.readiness_only === true) {
    return {...base, capture_kind: 'readiness', ready: state === 'ready' || state === 'empty', readiness,
      wait_selector: waitSelector};
  }
  if (state !== 'ready' && state !== 'empty') {
    return failure(state === 'loading' ? 'comment_content_loading' : 'comment_component_missing',
      'The initial comment content is not ready; no comment snapshot was acquired.', readiness);
  }
  const readText = (node) => {
    if (!node) return '';
    if (node.nodeType === Node.TEXT_NODE) return node.textContent;
    if (node.nodeType !== Node.ELEMENT_NODE) return '';
    if (node.tagName === 'IMG') return node.getAttribute('alt') || '';
    if (node.tagName === 'BR') return '\n';
    return [...node.childNodes].map(readText).join('');
  };
  const omittedMedia = [];
  const decorativeLinkIcon = (img) => {
    const link = img.closest('a[data-type="link"]');
    const style = img.getAttribute('style') || '';
    const linkStyle = link?.getAttribute('style') || '';
    return !!link && !img.getAttribute('alt')
      && /width:\s*var\(--icon-width\)/.test(style)
      && /height:\s*var\(--icon-height\)/.test(style)
      && linkStyle.includes('--icon-width:') && linkStyle.includes('--icon-height:');
  };
  function comment(element, isPreview) {
    const shadow = element?.shadowRoot;
    const info = shadow?.querySelector('bili-comment-user-info')?.shadowRoot;
    const link = info?.querySelector('#user-name a');
    const uid = info?.querySelector('#user-name')?.getAttribute('data-user-profile-id')
      || link?.href.match(/space\.bilibili\.com\/(\d+)/)?.[1] || '';
    const content = shadow?.querySelector('bili-rich-text')?.shadowRoot?.querySelector('#contents');
    const actions = shadow?.querySelector('bili-comment-action-buttons-renderer')?.shadowRoot;
    const pubdate = actions?.querySelector('#pubdate');
    const replyTarget = /^\u56de\u590d\s*@/.test(content?.textContent || '')
      ? [...content.querySelectorAll('a[href]')]
        .find((a) => /space\.bilibili\.com\/\d+/.test(a.href)) : null;
    const picturesHost = shadow?.querySelector('bili-comment-pictures-renderer');
    const pictures = [...(picturesHost?.shadowRoot?.querySelectorAll('#content img') || [])];
    const inlinePictures = [...(content?.querySelectorAll('img') || [])]
      .filter((img) => !/^\[.+\]$/.test(img.getAttribute('alt') || '')
        && !/\/bfs\/emote\//.test(img.getAttribute('src') || '')
        && !img.closest('a[data-type="search"]') && !decorativeLinkIcon(img));
    if (picturesHost && visible(picturesHost) && !pictures.length) {
      omittedMedia.push({author_id: uid, reason: 'Visible picture container has not loaded image nodes.'});
    }
    const images = [];
    for (const img of [...pictures, ...inlinePictures]) {
      const source = img.currentSrc || img.getAttribute('src');
      try {
        const url = new URL(source || '', location.href);
        if (!source || !/^https?:$/.test(url.protocol)) throw new Error('Unresolved media URL');
        images.push({url: url.href, alt: img.getAttribute('alt') || 'Comment attachment', source_url: options.url});
      } catch {
        omittedMedia.push({author_id: uid, reason: 'Image node has no usable HTTP(S) source URL.'});
      }
    }
    for (const media of [
      ...(content?.querySelectorAll('video, audio') || []),
      ...(shadow?.querySelectorAll('video, audio') || [])
    ]) {
      if (visible(media)) omittedMedia.push({author_id: uid, reason: 'Visible audio/video attachment requires separate capture.'});
    }
    return {
      platform_comment_id: element?.getAttribute('data-rpid') || null,
      author: {id: uid, name: link?.innerText?.trim() || ''},
      text: readText(content).trim(),
      images,
      created_at: null,
      created_display: pubdate?.innerText?.trim() || '',
      is_default_preview: !!isPreview,
      reply_to_name: replyTarget?.textContent?.trim().replace(/^@/, '').replace(/[:\uff1a]\s*$/, '') || '',
      reply_to_author_id: replyTarget?.href.match(/space\.bilibili\.com\/(\d+)/)?.[1] || '',
      likes_display: actions?.querySelector('#like #count')?.innerText?.trim() || '',
      replies: []
    };
  }
  const threads = [];
  const pending = [];
  for (const [index, element] of elements.entries()) {
    const shadow = element.shadowRoot;
    const top = comment(shadow?.querySelector('bili-comment-renderer'), false);
    const repliesRoot = shadow?.querySelector('bili-comment-replies-renderer')?.shadowRoot;
    const more = repliesRoot?.querySelector('#view-more');
    const moreText = visible(more) ? more.innerText.trim() : '';
    top.replies = [...(repliesRoot?.querySelectorAll('bili-comment-reply-renderer') || [])]
      .map((reply) => comment(reply, previewPhase === 'initial'));
    threads.push(top);
    if (moreText) pending.push({root_index:index, text:moreText});
  }
  const authorLink = document.querySelector('a.up-name');
  return {
    ...base,
    capture_kind: 'snapshot',
    observed_author_id: authorLink?.href.match(/space\.bilibili\.com\/(\d+)/)?.[1] || null,
    threads,
    acquisition: {
      root_scan_complete: terminal,
      replies_complete: terminal && !pending.length
        && previewPhase === 'initial',
      total_count: total,
      root_count: null,
      omitted_media: omittedMedia,
      continuation: pending.map((x) => 'root ' + x.root_index + ': ' + x.text).join('; '),
      notes: 'Rendered DOM snapshot. Comment times retain displayed precision. '
        + (terminal ? 'The root-list terminal marker is visible. ' : 'The root-list terminal marker is not visible. ')
        + 'Expanded reply pages require separate traversal evidence.'
    },
    diagnostics: {
      readiness,
      preview_phase: previewPhase,
      warnings: legacyIndices ? ['Legacy root indices are ignored; capture an explicit initial preview before expansion.'] : [],
      loaded_root_count: threads.length,
      loaded_comment_count: threads.reduce((n, x) => n + 1 + x.replies.length, 0),
      pending_expansions: pending,
      end_text: endText,
      total_display: countText,
      paused: [...document.querySelectorAll('video')].every((video) => video.paused || video.ended)
    }
  };
})
