(async (width, height) => {
  const links = Array.from(document.querySelectorAll('.songs a'), link => link.href);
  if (!links.length) throw new Error('No song links found on the home page');

  const report = {
    width,
    height,
    songs: links.length,
    fully_visible: 0,
    tab_horizontal_scroll: 0,
    page_horizontal_scroll: 0,
  };

  async function measureSongs() {
    const frame = document.createElement('iframe');
    frame.style.cssText = `position: fixed; inset: 0 auto auto 0; border: 0;
      visibility: hidden; width: ${width}px; height: ${height}px;`;
    try {
      while (links.length) {
        const url = links.pop();
        await new Promise(resolve => {
          frame.onload = resolve;
          frame.src = url;
          if (!frame.isConnected) document.body.append(frame);
        });
        const page = frame.contentDocument;
        const tab = page?.querySelector('pre.tab');
        if (!tab) {
          throw new Error(`No tab at ${url} (${width}x${height}, loaded ${page?.URL ?? 'no page'})`);
        }

        const viewport = page.documentElement;
        const bounds = tab.getBoundingClientRect();
        const tabScrolls = tab.scrollWidth > tab.clientWidth;
        const pageScrolls = viewport.scrollWidth > viewport.clientWidth;
        if (tabScrolls) report.tab_horizontal_scroll++;
        if (pageScrolls) report.page_horizontal_scroll++;
        if (bounds.top >= 0 && bounds.bottom <= viewport.clientHeight &&
            bounds.left >= 0 && bounds.right <= viewport.clientWidth &&
            tab.scrollHeight <= tab.clientHeight && !tabScrolls) {
          report.fully_visible++;
        }
      }
    } finally {
      frame.remove();
    }
  }

  const workers = Math.min(6, links.length);
  await Promise.all(Array.from({length: workers}, measureSongs));
  return report;
})
