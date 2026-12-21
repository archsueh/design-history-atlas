(() => {
  'use strict';

  const D = window.BANK_DATA;
  const STORAGE_KEY = `${D.meta.storagePrefix}.progress.v1`;
  const $ = (sel, root = document) => root.querySelector(sel);
  const esc = value => String(value ?? '').replace(/[&<>"']/g, m => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[m]));

  const loadProgress = () => {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || '{"responses":{}}');
    } catch (error) {
      return { responses: {} };
    }
  };

  const progress = loadProgress();
  progress.responses ||= {};
  const saveProgress = () => localStorage.setItem(STORAGE_KEY, JSON.stringify(progress));

  const state = {
    route: D.meta.defaultRoute || 'home',
    periodId: D.worldHistory.periods[0]?.id,
    subject: D.framework.subjects[0]?.id,
    atlasId: D.atlas.links[0]?.id,
    atlasLoaded: false
  };

  const typeName = id => D.framework.questionTypes.find(x => x.id === id)?.name || id;
  const periodName = id => D.worldHistory.periods.find(x => x.id === id)?.title || '';
  function atlasUrl(link, embed = false) {
    const url = new URL(D.atlas.provider.demo);
    Object.entries(link.target || {}).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        url.searchParams.set(key, String(value));
      }
    });
    if (embed) url.searchParams.set('embed', '1');
    return url.toString();
  }
  const responseOf = id => progress.responses[id] ||= {};
  const isAnswered = q => {
    const r = progress.responses[q.id];
    if (!r) return false;
    return q.type === 'choice' ? Number.isInteger(r.choice) : Number.isInteger(r.rating);
  };

  function shell() {
    return `
      <div class="app">
        <header class="topbar">
          <div class="brand">设计史论题库总库</div>
          <div class="brand-sub">通用版 · 世界史坐标</div>
          <span class="badge">本地进度 · 单文件构建</span>
          <div class="top-spacer"></div>
          <div class="top-stat" id="topStat"></div>
        </header>
        <div class="layout">
          <aside class="sidebar">
            <div class="nav-group">
              <h3>学习</h3>
              <button class="nav-btn" data-route="home">总览</button>
              <button class="nav-btn" data-route="history">世界史坐标</button>
              <button class="nav-btn" data-route="atlas">历史地图</button>
              <button class="nav-btn" data-route="framework">知识框架</button>
              <button class="nav-btn" data-route="exam">题库自测</button>
              <button class="nav-btn" data-route="sources">资料来源</button>
            </div>
            <div class="side-note">
              代码、结构化数据和构建脚本分离；最终可构建为一个无外部依赖的 HTML。个人教材语料与商业题库不进入公开数据目录。
            </div>
          </aside>
          <main class="main"><div class="container" id="view"></div></main>
        </div>
      </div>`;
  }

  function homeView() {
    const periodCount = D.worldHistory.periods.length;
    const unitCount = D.framework.subjects.reduce((sum, x) => sum + x.units.length, 0);
    const questionCount = D.questions.length;
    const doneCount = D.questions.filter(isAnswered).length;
    return `
      <div class="page-head">
        <h1>把世界通史坐标、设计史框架和题库收进同一个仓库</h1>
        <p>先建立历史语境，再记忆流派、器物、人物和题目。当前版本是可运行的数据驱动骨架，题目和章节可继续按 JSON 扩充。</p>
      </div>
      <div class="grid cols-4">
        <div class="card stat"><div class="num">${periodCount}</div><div class="lbl">世界史时期</div></div>
        <div class="card stat"><div class="num">${unitCount}</div><div class="lbl">通用知识单元</div></div>
        <div class="card stat"><div class="num">${questionCount}</div><div class="lbl">示例题目</div></div>
        <div class="card stat"><div class="num">${doneCount}/${questionCount}</div><div class="lbl">已记录掌握度</div></div>
      </div>
      <div class="grid cols-2" style="margin-top:14px">
        <section class="card hero">
          <h2>从历史坐标进入</h2>
          <p>按古代、中古、近代、两次大战之间和战后六个阶段，查看政治经济脉络如何影响工艺、设计运动和职业设计师的出现。</p>
          <div class="actions">
            <button class="btn dark" data-go="history">打开世界史坐标</button>
            <button class="btn" data-go="atlas">中国史地图</button>
          </div>
        </section>
        <section class="card">
          <h2>题库闭环</h2>
          <p>选择题自动判分；名词解释、简答和论述先自己回忆，再展开得分点并记录自评等级。进度只保存在当前浏览器。</p>
          <div class="actions"><button class="btn primary" data-go="exam">进入题库</button></div>
        </section>
      </div>
      <div class="notice">
        <strong>版权边界：</strong>当前只包含自编示例题和结构化框架。教材 OCR、商业题库、机构讲义与来源不明真题应放在 <code>private-data/</code> 或通过后续导入功能使用，不直接提交公开仓库。
      </div>`;
  }

  function historyView() {
    const period = D.worldHistory.periods.find(x => x.id === state.periodId) || D.worldHistory.periods[0];
    return `
      <div class="page-head">
        <h1>世界史坐标</h1>
        <p>来源为本地《世界史时间轴.pdf》的六页结构整理；这里不把历史事件年表等同于设计史考点，而是补充设计现象背后的社会、技术和经济语境。</p>
      </div>
      <div class="split">
        <section class="card list">
          ${D.worldHistory.periods.map(p => `
            <button class="list-btn ${p.id === period.id ? 'active' : ''}" data-period="${p.id}">
              <strong>${esc(p.title)}</strong>
              <span class="range">${esc(p.range)}</span>
            </button>`).join('')}
        </section>
        <section class="card">
          <h2>${esc(period.title)} <span class="pill world">${esc(period.range)}</span></h2>
          <p>${esc(period.summary)}</p>
          <div class="grid cols-3">
            ${period.lanes.map(lane => `
              <div class="lane">
                <h4>${esc(lane.name)}</h4>
                <ul>${lane.items.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
              </div>`).join('')}
          </div>
          <div class="design-box">
            <strong>与设计史的连接</strong>
            <ul>${period.designContext.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
          </div>
          <h3>关键时间点</h3>
          <div>${period.events.map(e => `
            <div class="timeline-event"><span class="year">${esc(e.year)}</span>${esc(e.label)}</div>
          `).join('')}</div>
        </section>
      </div>`;
  }

  function atlasView() {
    const provider = D.atlas.provider;
    const link = D.atlas.links.find(x => x.id === state.atlasId) || D.atlas.links[0];
    const fullUrl = atlasUrl(link, false);
    const embedUrl = atlasUrl(link, true);
    return `
      <div class="page-head">
        <h1>历史地图</h1>
        <p>把中国设计史时期定位到江山时序的疆域、城市、事件和人物路线。地图由上游站点渲染，当前仓库只维护设计史专题与地图参数的映射。</p>
      </div>
      <div class="notice">
        <strong>${esc(provider.name)}</strong><br>
        ${esc(provider.license)}<br>
        ${esc(provider.integration)}
        <div class="actions">
          <a class="btn" href="${esc(provider.repo)}" target="_blank" rel="noreferrer">上游代码仓库</a>
          <a class="btn primary" href="${esc(provider.demo)}" target="_blank" rel="noreferrer">打开完整地图</a>
        </div>
      </div>
      <div class="split atlas-layout">
        <section class="card list">
          ${D.atlas.links.map(x => `
            <button class="list-btn ${x.id === link.id ? 'active' : ''}" data-atlas="${x.id}">
              <strong>${esc(x.designPeriod)}</strong>
              <span class="range">${esc(x.title)}</span>
            </button>`).join('')}
        </section>
        <section class="card">
          <h2>${esc(link.designPeriod)} · ${esc(link.title)}</h2>
          <p>${esc(link.why)}</p>
          <div class="actions">
            <button class="btn primary" data-atlas-load>${state.atlasLoaded ? '刷新嵌入地图' : '加载嵌入地图'}</button>
            <a class="btn" href="${esc(fullUrl)}" target="_blank" rel="noreferrer">在新窗口定位</a>
          </div>
          <div class="atlas-stage">
            ${state.atlasLoaded ? `
              <iframe class="atlas-frame" src="${esc(embedUrl)}" title="${esc(link.title)}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
            ` : `
              <div class="atlas-placeholder">
                <strong>地图按需加载</strong>
                <p>点击“加载嵌入地图”后会连接上游站点；也可以在新窗口打开完整交互。</p>
              </div>
            `}
          </div>
        </section>
      </div>`;
  }

  function frameworkView() {
    const subject = D.framework.subjects.find(x => x.id === state.subject) || D.framework.subjects[0];
    return `
      <div class="page-head">
        <h1>通用知识框架</h1>
        <p>不绑定特定院校代码；确定目标院校后，可在自己的题库数据中增加院校、参考书、题型分值和官方大纲字段。</p>
      </div>
      <div class="segmented">
        ${D.framework.subjects.map(x => `<button class="${x.id === subject.id ? 'active' : ''}" data-subject="${x.id}">${esc(x.name.split(' / ')[0])}</button>`).join('')}
      </div>
      <section class="card">
        <h2>${esc(subject.name)}</h2>
        <ol class="framework-list">${subject.units.map(x => `<li>${esc(x)}</li>`).join('')}</ol>
      </section>
      <section class="card" style="margin-top:14px">
        <h2>题型与答题骨架</h2>
        <div class="grid cols-2">
          ${D.framework.questionTypes.map(t => `
            <div class="answer"><h4>${esc(t.name)}</h4><p style="margin:0">${esc(t.skeleton)}</p></div>
          `).join('')}
        </div>
      </section>`;
  }

  function choiceBody(q, r) {
    const answered = Number.isInteger(r.choice);
    return `
      <div class="options">
        ${q.options.map((opt, i) => {
          let cls = 'option';
          if (answered && i === q.answerIndex) cls += ' correct';
          if (answered && i === r.choice && i !== q.answerIndex) cls += ' wrong';
          return `<button class="${cls}" data-choice="${i}" ${answered ? 'disabled' : ''}>${String.fromCharCode(65 + i)}. ${esc(opt)}</button>`;
        }).join('')}
      </div>
      ${answered ? `<div class="answer"><h4>解析</h4><p style="margin:0">${esc(q.explanation || '')}</p></div>` : ''}`;
  }

  function subjectiveBody(q, r) {
    const a = q.answer || {};
    return `
      <div class="actions">
        <button class="btn" data-reveal="${q.id}">${r.revealed ? '收起答案骨架' : '展开答案骨架'}</button>
      </div>
      ${r.revealed ? `
        <div class="answer">
          ${a.summary ? `<p>${esc(a.summary)}</p>` : ''}
          ${a.points ? `<h4>得分点</h4><ul>${a.points.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}
          ${a.examples ? `<h4>案例/作品</h4><div class="pill-row">${a.examples.map(x => `<span class="pill exam">${esc(x)}</span>`).join('')}</div>` : ''}
        </div>` : ''}
      <div class="rate-row">
        ${[['0', '没记住'], ['1', '有印象'], ['2', '能列要点'], ['3', '可完整作答']].map(([v, label]) => `
          <button class="rate-btn ${r.rating === Number(v) ? 'active' : ''}" data-rate="${v}">${label}</button>
        `).join('')}
      </div>`;
  }

  function examView() {
    return `
      <div class="page-head">
        <h1>题库自测</h1>
        <p>当前仅包含 ${D.questions.length} 道结构示例。后续可把 JSON 题目按章节、时期、题型、院校和掌握状态扩展。</p>
      </div>
      ${D.questions.map(q => {
        const r = responseOf(q.id);
        return `
          <section class="card q-card ${esc(q.type)}" data-qid="${esc(q.id)}">
            <div class="q-head">
              <div>
                <div class="q-title">${esc(q.question)}</div>
                <div class="pill-row">
                  <span class="pill exam">${esc(typeName(q.type))}</span>
                  <span class="pill world">${esc(periodName(q.periodId))}</span>
                  ${(q.tags || []).map(t => `<span class="pill">${esc(t)}</span>`).join('')}
                </div>
              </div>
            </div>
            ${q.type === 'choice' ? choiceBody(q, r) : subjectiveBody(q, r)}
          </section>`;
      }).join('')}`;
  }

  function sourcesView() {
    return `
      <div class="page-head"><h1>资料来源与数据边界</h1><p>本地资料只记录路径和整理摘要；公开链接仅作为题型与通用范围样例。</p></div>
      <section class="card">
        <h2>本地资料</h2>
        ${D.sources.local.map(x => `
          <div class="source-item">
            <span class="source-kind">${esc('PDF')}</span><strong>${esc(x.title)}</strong>
            <p>${esc(x.note)}</p>
            <code>${esc(x.path)}</code>
          </div>`).join('')}
      </section>
      <section class="card" style="margin-top:14px">
        <h2>公开大纲样例</h2>
        ${D.sources.publicSyllabi.map(x => `
          <div class="source-item">
            <span class="source-kind">链接</span><a href="${esc(x.url)}" target="_blank" rel="noreferrer">${esc(x.title)}</a>
            <p>${esc(x.note)}</p>
          </div>`).join('')}
      </section>
      <div class="notice">${esc(D.sources.copyright)}</div>`;
  }

  const views = {
    home: homeView,
    history: historyView,
    atlas: atlasView,
    framework: frameworkView,
    exam: examView,
    sources: sourcesView
  };

  function updateChrome() {
    document.querySelectorAll('[data-route]').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.route === state.route);
    });
    const done = D.questions.filter(isAnswered).length;
    $('#topStat').textContent = `学习记录 ${done}/${D.questions.length}`;
  }

  function render() {
    if (!views[state.route]) state.route = 'home';
    $('#view').innerHTML = views[state.route]();
    updateChrome();
  }

  function go(route) {
    state.route = route;
    if (location.hash !== `#/${route}`) location.hash = `#/${route}`;
    render();
  }

  document.addEventListener('click', event => {
    const routeBtn = event.target.closest('[data-route],[data-go]');
    if (routeBtn) {
      go(routeBtn.dataset.route || routeBtn.dataset.go);
      return;
    }

    const periodBtn = event.target.closest('[data-period]');
    if (periodBtn) {
      state.periodId = periodBtn.dataset.period;
      render();
      return;
    }

    const atlasBtn = event.target.closest('[data-atlas]');
    if (atlasBtn) {
      state.atlasId = atlasBtn.dataset.atlas;
      state.atlasLoaded = true;
      render();
      return;
    }

    const atlasLoadBtn = event.target.closest('[data-atlas-load]');
    if (atlasLoadBtn) {
      state.atlasLoaded = true;
      render();
      return;
    }

    const subjectBtn = event.target.closest('[data-subject]');
    if (subjectBtn) {
      state.subject = subjectBtn.dataset.subject;
      render();
      return;
    }

    const choiceBtn = event.target.closest('[data-choice]');
    if (choiceBtn) {
      const id = choiceBtn.closest('.q-card')?.dataset.qid;
      if (!id) return;
      const r = responseOf(id);
      if (Number.isInteger(r.choice)) return;
      r.choice = Number(choiceBtn.dataset.choice);
      saveProgress();
      render();
      return;
    }

    const revealBtn = event.target.closest('[data-reveal]');
    if (revealBtn) {
      const r = responseOf(revealBtn.dataset.reveal);
      r.revealed = !r.revealed;
      saveProgress();
      render();
      return;
    }

    const rateBtn = event.target.closest('[data-rate]');
    if (rateBtn) {
      const id = rateBtn.closest('.q-card')?.dataset.qid;
      if (!id) return;
      const r = responseOf(id);
      r.rating = Number(rateBtn.dataset.rate);
      r.revealed = true;
      saveProgress();
      render();
    }
  });

  window.addEventListener('hashchange', () => {
    const route = location.hash.replace(/^#\//, '');
    if (route && route !== state.route) {
      state.route = route;
      render();
    }
  });

  document.getElementById('app').innerHTML = shell();
  const initialRoute = location.hash.replace(/^#\//, '');
  if (views[initialRoute]) state.route = initialRoute;
  render();
})();
