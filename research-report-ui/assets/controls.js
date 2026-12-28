(() => {
  const all = query => Array.from(document.querySelectorAll(query));
  const find = document.querySelector('#find');
  if (find) {
    const parts = all('.chapter');
    const links = all('nav a');
    const update = () => {
      const word = find.value.trim().toLowerCase();
      document.querySelector('#overview-table').hidden = !!word;
      let count = 0;
      for (const part of parts) {
        part.hidden = !part.textContent.toLowerCase().includes(word);
        if (!part.hidden) count++;
      }
      document.querySelector('#result').textContent = count ? '显示 '+count+' / '+parts.length+' 段' : '未找到，试试更短的关键词。';
    };
    const reset = () => {find.value='';update();};
    const track = () => {
      const hash = location.hash || '#overview';
      for (const link of links) {
        if (hash === link.hash || (hash.startsWith('#src-') && link.hash === '#sources'))
          link.setAttribute('aria-current','location');
        else link.removeAttribute('aria-current');
      }
      if (hash.startsWith('#part-') && parts.some(p => '#'+p.id === hash && p.hidden)) reset();
    };
    find.addEventListener('input',update);
    document.querySelector('#clear').addEventListener('click',() => {reset();find.focus();});
    for (const link of links) link.addEventListener('click',reset);
    window.addEventListener('hashchange',track);
    update();track();
  }
  const buttons = all('.options button');
  if (buttons.length) {
    const rows = all('.comparison tbody tr');
    const show = active => {
      buttons.forEach((button,i) => {
        const chosen = active === i;
        button.setAttribute('aria-pressed', String(chosen));
        button.querySelector('.picked').textContent = chosen ? '当前预览' : '查看影响';
        document.getElementById(button.getAttribute('aria-controls')).hidden = !chosen;
        if (chosen) rows[i].setAttribute('aria-current','true');
        else rows[i].removeAttribute('aria-current');
      });
    };
    buttons.forEach((button,i) => button.addEventListener('click',() => show(i)));
    show(0);
    const opened = new Set();
    window.addEventListener('beforeprint', () => {
      all('details:not([open])').forEach(node => {opened.add(node);node.open=true;});
    });
    window.addEventListener('afterprint', () => {
      opened.forEach(node => {node.open=false;});opened.clear();
    });
  }
})();
