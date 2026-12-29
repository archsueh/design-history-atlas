(() => {
  'use strict';

  const D = window.BANK_DATA;
  const THEORY_MODULES = {
    design: D.designTheory || { name: '设计学概论', groups: [] },
    art: D.artTheory || { name: '艺术学概论', groups: [] }
  };
  const STORAGE_KEY = `${D.meta.storagePrefix}.progress.v1`;
  const $ = (sel, root = document) => root.querySelector(sel);
  const esc = value => String(value ?? '').replace(/[&<>"']/g, m => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[m]));
  const PRONUNCIATION_HINTS = {
    '髹': 'xiū',
    '窠': 'kē',
    '瑁': 'mào',
    '斝': 'jiǎ',
    '觚': 'gū',
    '觯': 'zhì',
    '鬲': 'lì',
    '甗': 'yǎn',
    '甑': 'zèng',
    '罍': 'léi',
    '盉': 'hé',
    '鍪': 'móu',
    '瓿': 'bù',
    '卣': 'yǒu',
    '簋': 'guǐ',
    '鋬': 'pàn'
  };
  const annotatePronunciation = html => Object.entries(PRONUNCIATION_HINTS).reduce((result, [char, pinyin]) => {
    const pattern = new RegExp(`${char}(?![（(]${pinyin}[）)])`);
    return result.replace(pattern, `${char}（${pinyin}）`);
  }, html);
  const longText = value => annotatePronunciation(esc(value).replace(/\n/g, '<br>'));
  const questionHtml = q => longText(q.question)
    .replace(/_{3,}/g, '<span class="fill-slot" aria-label="填空位"></span>')
    .replace(/（\s*）|\(\s*\)/g, '<span class="fill-slot" aria-label="填空位"></span>');

  function formatAnswerInline(text) {
    const safe = annotatePronunciation(esc(text));
    const m = safe.match(/^([^：。，；！？（）]{1,16})：([\s\S]*)$/);
    if (m) return `<strong class="ans-label">${m[1]}：</strong>${m[2]}`;
    return safe;
  }

  function isShortHeading(text) {
    const t = String(text || '').trim();
    return t.length > 0 && t.length <= 14 && !/[：。，；！？]/.test(t);
  }

  function formatAnswerItemBody(text) {
    if (isShortHeading(text)) {
      return `<strong class="ans-label">${annotatePronunciation(esc(String(text).trim()))}</strong>`;
    }
    return formatAnswerInline(text);
  }

  function formatAnswerHtml(text) {
    const rawLines = String(text || '').split(/\r?\n/);
    const blocks = [];
    let listItems = [];
    let subheadLevel = 0;
    const flushList = () => {
      if (listItems.length) {
        blocks.push(`<div class="ans-list">${listItems.join('')}</div>`);
        listItems = [];
      }
      subheadLevel = 0;
    };
    rawLines.forEach(line => {
      const s = line.trim();
      if (!s) { flushList(); return; }
      const l1 = s.match(/^（(\d+)）([\s\S]*)$/);
      const l2 = s.match(/^([①-⑳])[\s、.]?([\s\S]*)$/);
      const l3 = s.match(/^([a-z])[．.、]\s*([\s\S]*)$/);
      const isCredit = !l1 && !l2 && !l3 && s.length <= 60 && (
        /《[^》]+》.*(?:配套|模拟试题|详解)/.test(s) || /^(?:来源|出处|整理自)[:：]/.test(s)
      );
      if (l1) {
        const sub = isShortHeading(l1[2]);
        subheadLevel = sub ? 1 : 0;
        listItems.push(`<div class="ans-item l1${sub ? ' is-subhead' : ''}"><span class="ans-marker">（${l1[1]}）</span><span class="ans-body">${formatAnswerItemBody(l1[2])}</span></div>`);
      } else if (l2) {
        const sub = isShortHeading(l2[2]);
        subheadLevel = sub ? 2 : 0;
        listItems.push(`<div class="ans-item l2${sub ? ' is-subhead' : ''}"><span class="ans-marker">${l2[1]}</span><span class="ans-body">${formatAnswerItemBody(l2[2])}</span></div>`);
      } else if (l3) {
        const sub = isShortHeading(l3[2]);
        subheadLevel = sub ? 3 : 0;
        listItems.push(`<div class="ans-item l3${sub ? ' is-subhead' : ''}"><span class="ans-marker">${l3[1]}．</span><span class="ans-body">${formatAnswerItemBody(l3[2])}</span></div>`);
      } else if (isCredit) {
        flushList();
        blocks.push(`<div class="ans-credit">${annotatePronunciation(esc(s))}</div>`);
      } else if (subheadLevel > 0 && listItems.length) {
        listItems.push(`<div class="ans-para pl${subheadLevel}">${formatAnswerInline(s)}</div>`);
      } else {
        flushList();
        blocks.push(`<p class="ans-p">${annotatePronunciation(esc(s))}</p>`);
      }
    });
    flushList();
    return blocks.join('');
  }

  const loadProgress = () => {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || '{"responses":{}}');
    } catch (error) {
      return { responses: {} };
    }
  };

  const progress = loadProgress();
  progress.responses ||= {};
  progress.marks ||= {};
  const saveProgress = () => localStorage.setItem(STORAGE_KEY, JSON.stringify(progress));

  const state = {
    route: D.meta.defaultRoute || 'home',
    periodId: D.worldHistory.periods[0]?.id,
    artPeriodId: D.artHistory.periods[0]?.id,
    artFrameworkMode: 'axis',
    artAxisRegion: 'compare',
    artAxisPeriod: 'all',
    artAxisSelected: null,
    artAxisFit: false,
    subject: D.framework.subjects[0]?.id,
    frameworkMode: 'panorama',
    designStyleSelected: null,
    designStyleFit: true,
    frameworkHighlightIndex: null,
    atlasScope: 'china',
    atlasId: D.atlas.links[0]?.id,
    atlasLoaded: false,
    compareYear: D.atlas.compareYears[0]?.year,
    compareLoaded: false,
    examType: 'all',
    examUnitFilter: 'all',
    examMode: 'list',
    examTab: 'quiz',
    examQuery: '',
    examMarkFilter: 'all',
    examSort: 'default',
    examPage: 1,
    examPageSize: 40,
    examSelected: {},
    examExpanded: {},
    examRandomIds: null,
    examNotice: null,
    examAnswers: false,
    mapCollection: null,
    timelineChapter: 'all',
    timelineRegion: 'all',
    timelineSelected: null,
    artTimelinePeriod: 'all',
    artTimelineRegion: 'all',
    artTimelineSelected: null
  };

  const normalizeQuestion = q => {
    const options = (q.options || []).map(o => (typeof o === 'string' ? o : o.text));
    let answerIndex = q.answerIndex;
    if (q.type === 'choice' && !Number.isInteger(answerIndex)) {
      const keySource = String(q.answerKeyBlob || q.answerText || q.answer?.summary || '');
      const match = keySource.match(/[A-D]/);
      if (match) answerIndex = 'ABCD'.indexOf(match[0]);
    }
    return { ...q, options, answerIndex };
  };
  const SOURCE_CATALOG = D.sourceCatalog || { documents: [] };
  const MINDMAP_TREES = D.mindmapTrees || { trees: [] };
  const MOVEMENT_TIMELINE = D.movementTimeline || { movements: [] };
  const ART_TIMELINE = D.artTimeline || { movements: [] };
  const questionSource = D.bankQuestions || [];
  const QUESTIONS = questionSource.map(normalizeQuestion);
  const QUESTION_BY_ID = new Map(QUESTIONS.map(q => [q.id, q]));
  const QB_HAYSTACK = new Map();

  const typeName = id => D.framework.questionTypes.find(x => x.id === id)?.name || id;

  function sourceLocatorOf(ref, catalogDoc) {
    if (ref.locator) return ref.locator;
    const page = ref.page || null;
    if (!page) return '';
    return catalogDoc?.medium === 'scanned-ocr'
      ? `PDF p.${page}；OCR p${String(page).padStart(4, '0')}`
      : `PDF p.${page}`;
  }

  function sourceRefsOf(q) {
    let refs = [];
    if (Array.isArray(q.sourceRefs) && q.sourceRefs.length) {
      refs = q.sourceRefs;
    } else if (q.sourceTitle || q.sourceDoc) {
      refs = [{
        title: q.sourceTitle || q.sourceDoc,
        shortTitle: q.sourceShortTitle || q.sourceTitle || q.sourceDoc,
        mediumLabel: q.sourceKind || '',
        page: q.sourcePage || null,
        locator: q.sourceLocator || ''
      }];
    }
    return refs.map(ref => {
      const catalogDoc = SOURCE_CATALOG.documents.find(x => x.shaPrefix === ref.docId);
      const title = ref.title || catalogDoc?.title || ref.docId || '未登记底本';
      return {
        ...ref,
        title,
        shortTitle: ref.shortTitle || catalogDoc?.shortTitle || title,
        originalWork: ref.originalWork || catalogDoc?.originalWork || '',
        mediumLabel: ref.mediumLabel || (catalogDoc?.medium === 'scanned-ocr'
          ? '扫描影印/OCR'
          : catalogDoc?.medium === 'text-pdf' ? '文本 PDF' : ''),
        locator: sourceLocatorOf(ref, catalogDoc)
      };
    });
  }

  function sourceLabel(q) {
    return sourceRefsOf(q).map(r => {
      const name = r.shortTitle || r.title || '';
      const page = r.locator || (r.page ? `PDF p.${r.page}` : '');
      return [name, page].filter(Boolean).join(' · ');
    }).join('；');
  }
  const periodName = id => D.worldHistory.periods.find(x => x.id === id)?.title || '';
  function atlasUrl(link, embed = false) {
    const provider = link.map === 'world' ? D.atlas.worldProvider : D.atlas.provider;
    const url = new URL(provider.demo);
    Object.entries(link.target || {}).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        url.searchParams.set(key, String(value));
      }
    });
    if (embed && link.map !== 'world') url.searchParams.set('embed', '1');
    return url.toString();
  }
  function compareUrls(year) {
    const provider = D.atlas.compareProvider;
    const china = new URL(provider.chinaDemo);
    china.searchParams.set('year', String(year));
    china.searchParams.set('lang', 'zh');
    const world = new URL(provider.worldDemo);
    world.searchParams.set('year', String(year));
    world.searchParams.set('view', 'globe');
    return { china: china.toString(), world: world.toString() };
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
          <button class="brand" type="button" data-route="home" aria-label="返回总览">史论与设计坐标总库</button>
          <div class="brand-sub">设计史 · 设计理论 · 世界史 · 艺术史 · 中外地图</div>
          <span class="badge">数据驱动 · 本地进度</span>
          <div class="top-spacer"></div>
          <div class="top-stat" id="topStat"></div>
        </header>
        <div class="layout">
          <aside class="sidebar">
            <div class="nav-group">
              <h3>总览</h3>
              <button class="nav-btn" data-route="home">总览</button>
            </div>
            <div class="nav-group">
              <h3>史论框架</h3>
              <button class="nav-btn" data-route="history">世界史坐标</button>
              <button class="nav-btn" data-route="art-theory">艺术学概论</button>
              <button class="nav-btn" data-route="art">艺术史框架</button>
              <button class="nav-btn" data-route="theory">设计学概论</button>
              <button class="nav-btn" data-route="framework">设计史框架</button>
            </div>
            <div class="nav-group">
              <h3>工具与题库</h3>
              <button class="nav-btn" data-route="compare">历史地图</button>
              <button class="nav-btn" data-route="exam">题库自测</button>
              <button class="nav-btn" data-route="sources">资料来源</button>
            </div>
            <div class="side-note">
              代码、结构化数据和构建脚本分离；最终可构建为一个无外部依赖的 HTML。题库、导图与运动年表以结构化 JSON 存于 data/ 并随构建内嵌。
            </div>
          </aside>
          <main class="main"><div class="container" id="view"></div></main>
        </div>
        <button class="back-to-top no-print" id="backToTop" type="button" hidden>返回顶部</button>
      </div>`;
  }

  function homeView() {
    const periodCount = D.worldHistory.periods.length;
    const designUnitCount = D.framework.subjects.reduce((sum, x) => sum + x.units.length, 0);
    const theoryNodeCount = Object.values(THEORY_MODULES).reduce(
      (sum, module) => sum + module.groups.reduce((groupSum, group) => groupSum + (group.nodes || []).length, 0),
      0
    );
    const questionCount = QUESTIONS.length;
    const doneCount = QUESTIONS.filter(isAnswered).length;
    return `
      <div class="page-head">
        <h1>学习总览</h1>
        <p>按「时空坐标 → 理论总纲 → 史论展开 → 题库检验」四步推进：时间轴与地图负责定位，概论建立答题语言，史论框架展开流派、作品与人物。</p>
      </div>
      <div class="grid cols-4 stat-grid">
        <div class="card stat"><div class="num">${periodCount}</div><div class="lbl">世界史时期</div></div>
        <div class="card stat"><div class="num">${designUnitCount}</div><div class="lbl">设计史框架单元</div></div>
        <div class="card stat"><div class="num">${theoryNodeCount}</div><div class="lbl">概论理论节点</div></div>
        <div class="card stat"><div class="num">${doneCount}/${questionCount}</div><div class="lbl">已练题数 / 可用题目</div></div>
      </div>
      <div class="home-path-grid">
        <section class="card home-step">
          <div class="home-step-no">01</div>
          <div>
            <h2>时空坐标</h2>
            <p>用世界史六期看政治经济与技术背景，用历史地图把设计现象放回疆域与地理格局。</p>
            <div class="actions">
              <button class="btn dark" data-go="history">世界史坐标</button>
              <button class="btn" data-go="compare">历史地图</button>
            </div>
          </div>
        </section>
        <section class="card home-step">
          <div class="home-step-no">02</div>
          <div>
            <h2>理论总纲</h2>
            <p>先建立学科概念、理论范畴与文献依据，答题时能有概念框架而不只背年代。</p>
            <div class="actions">
              <button class="btn" data-go="art-theory">艺术学概论</button>
              <button class="btn" data-go="theory">设计学概论</button>
            </div>
          </div>
        </section>
        <section class="card home-step">
          <div class="home-step-no">03</div>
          <div>
            <h2>史论展开</h2>
            <p>艺术史含「主干框架 / 年代刻度 / 时期明细」；设计史含「风格时间轴 / 全景长图 / 列表框架」。</p>
            <div class="actions">
              <button class="btn dark" data-go="art">艺术史框架</button>
              <button class="btn dark" data-go="framework">设计史框架</button>
            </div>
          </div>
        </section>
        <section class="card home-step">
          <div class="home-step-no">04</div>
          <div>
            <h2>题库检验</h2>
            <p>题库共 ${questionCount} 题（重复题已合并，含答案、解析与底本页码溯源）；支持试卷与自测卡片两种模式，学习进度只保存在本机浏览器。</p>
            <div class="actions">
              <button class="btn primary" data-go="exam">进入题库自测</button>
              <button class="btn" data-go="sources">资料来源与书目</button>
            </div>
          </div>
        </section>
      </div>
      <div class="notice">
        <strong>来源与版权说明：</strong>题库整理自公开流传的考研复习资料，已做同题合并、OCR 常见错字校正与底本页码溯源；仍可能残留少量解析偏差，页面保留底本页码与「解析待校对」标记供核对，版权归原作者所有。
      </div>`;
  }

  const UNIT_LIST = [];
  const UNIT_INDEX_MAP = new Map();
  (D.framework.subjects || []).forEach(sub => {
    (sub.units || []).forEach((u, idx) => {
      if (!u.id) return;
      const info = { id: u.id, shortTitle: u.shortTitle || u.title, title: u.title, subject: sub.id, index: idx };
      UNIT_LIST.push(info);
      UNIT_INDEX_MAP.set(u.id, info);
    });
  });
  const STYLE_IDS_SET = new Set((D.framework.styleAxis?.items || []).map(s => s.id));
  // 12 项精确同 slug 自动互认；另 1 项双语名核定的显式别名：
  // movement 'simplicity'（新简约与扁平化设计） ↔ styleAxis 'minimalism'（极简主义与新简约 Minimalism / New Simplicity）。
  // 主键结构一律不改，也不强行把晚现代、迷幻艺术等语义相近但非一一对应的 slug 混并。
  const STYLE_SLUG_ALIASES = { simplicity: 'minimalism' };

  function styleIdForMovement(movement) {
    if (!movement) return '';
    if (STYLE_IDS_SET.has(movement.id)) return movement.id;
    const alias = STYLE_SLUG_ALIASES[movement.id];
    return alias && STYLE_IDS_SET.has(alias) ? alias : '';
  }

  function movementForStyle(styleId) {
    const list = (MOVEMENT_TIMELINE.movements || []).filter(m => styleIdForMovement(m) === styleId);
    return list[0] || null;
  }

  const LENS_BADGE_LABEL = {
    'macro-interpretation': '宏观解释视角 · 非考点',
    'exchange-interpretation': '影响解读 · 非考点定论'
  };

  function renderLensCards(items, options = {}) {
    const list = (items || []).filter(Boolean);
    if (!list.length) return '';
    return `
      <section class="lens-block${options.compact ? ' compact' : ''}" data-lens-block="${esc(options.blockId || 'interpretation')}">
        <div class="lens-block-head">
          <h4>${esc(options.title || '解释视角（非考点结论）')}</h4>
          <span>删掉本区块后，上方事实陈述仍独立成立</span>
        </div>
        <div class="lens-grid">
          ${list.map(item => `
            <article class="lens-card" data-lens="${esc(item.lens || '')}">
              <span class="lens-tag">${esc(LENS_BADGE_LABEL[item.lens] || '解释视角 · 非考点')}</span>
              <h5 class="lens-card-title">${esc(item.title || '')}</h5>
              <p class="lens-card-text">${esc(item.text || '')}</p>
              ${item.sourceNote ? `<p class="lens-card-source">${esc(item.sourceNote)}</p>` : ''}
            </article>`).join('')}
        </div>
      </section>`;
  }

  function anchorTargetLabel(ref) {
    if (ref.refType === 'unit') {
      const u = UNIT_INDEX_MAP.get(ref.refId);
      return u ? `设计史框架 · ${u.shortTitle}` : ref.refId;
    }
    if (ref.refType === 'worldPeriod') {
      const p = (D.worldHistory.periods || []).find(x => x.id === ref.refId);
      return p ? `世界史坐标 · ${p.title}（${p.range}）` : ref.refId;
    }
    const p = (D.artHistory.periods || []).find(x => x.id === ref.refId);
    return p ? `艺术史框架 · ${p.title}（${p.range}）` : ref.refId;
  }

  function renderAnchors(anchors, sideTitle) {
    return `
      <div class="ex-side-col">
        <h4>${esc(sideTitle)}</h4>
        <ul class="ex-anchor-list">
          ${(anchors || []).map(ref => {
            const actionAttr = ref.refType === 'unit'
              ? `data-goto-unit="${esc(ref.refId)}"`
              : ref.refType === 'worldPeriod' ? `data-goto-world-period="${esc(ref.refId)}"` : `data-goto-art-period="${esc(ref.refId)}"`;
            return `
              <li class="ex-anchor-item">
                <div class="ex-anchor-meta">${esc(anchorTargetLabel(ref))}</div>
                <blockquote class="ex-anchor-quote">“${esc(ref.quote)}”</blockquote>
                <button type="button" class="btn ex-anchor-btn no-print" ${actionAttr}>打开对应事实条目</button>
              </li>`;
          }).join('')}
        </ul>
      </div>`;
  }

  function exchangeLinksView() {
    const cards = D.atlas.exchangeLinks || [];
    return `
      <div class="page-head">
        <h1>中外联动卡（真实交汇试点）</h1>
        <p>与「中外同年对照」「专题地图背景卡」分开：那两类是平行年代或时代背景参照；这里只收有可溯源交流机制的真实交汇试点。仅年代相近、平行现象或后人附会类比不收录。</p>
        ${mapToolTabs('exchange')}
      </div>
      <div class="ex-gate-strip no-print" aria-label="收录门槛说明">
        <div><strong>门槛① 时段重叠</strong><span>标注明确年份与重叠区间（跨代器物另注明流通期）</span></div>
        <div><strong>门槛② 交流渠道</strong><span>贸易、技术、迁徙/人物、使节、展览出版等具体机制</span></div>
        <div><strong>门槛③ 双向事实锚点</strong><span>两侧均引库内原文短句并附原文跳转，可脚本核验</span></div>
        <div><strong>门槛④ 解释分层</strong><span>事实对照在前，因果/影响解读放最后并打解释层徽标</span></div>
      </div>
      ${cards.length ? `
        <div class="ex-index no-print" aria-label="联动卡快速定位">
          ${cards.map((c, i) => `<button type="button" class="btn" data-exchange-jump="${esc(c.id)}">${String(i + 1).padStart(2, '0')} · ${esc(c.title.split('：')[0])}</button>`).join('')}
        </div>
        <div class="ex-card-stack">
          ${cards.map(c => `
            <article class="card exchange-card" id="exchange-card-${esc(c.id)}" data-exchange-id="${esc(c.id)}">
              <header class="ex-head">
                <div>
                  <span class="pill world">${esc(c.yearLabel)}</span>
                  <h2>${esc(c.title)}</h2>
                </div>
                <div class="ex-channels" aria-label="门槛② 交流渠道">
                  <span class="ex-gate-label">门槛② 交流渠道</span>
                  ${(c.channels || []).map(ch => `<span class="ex-channel-tag">${esc(ch)}</span>`).join('')}
                </div>
              </header>
              <div class="ex-overlap">
                <strong>门槛① 时段重叠核对</strong>
                <p>${esc(c.periodOverlapNote)}</p>
              </div>
              <div class="ex-sides">
                ${renderAnchors(c.chinaAnchors, c.sides?.china || '中国侧事实锚点')}
                ${renderAnchors(c.worldAnchors, c.sides?.world || '世界/外部侧事实锚点')}
              </div>
              <p class="ex-gate-caption">门槛③ 双向事实锚点：两侧均非空，引号内文字为该库内对象原文子串（由 tools/build.py 构建门禁强制校验）。</p>
              <section class="ex-facts">
                <h4>事实对照（考点事实层）</h4>
                <ul>${(c.facts || []).map(f => `<li>${esc(f)}</li>`).join('')}</ul>
              </section>
              ${renderLensCards(c.interpretation, { title: '门槛④ 影响与因果解读（解释层 · 非考点定论）', blockId: c.id })}
              <p class="ex-sources">依据与书目口径：${(c.sources || []).map(esc).join('；')}</p>
            </article>`).join('')}
        </div>` : '<div class="notice">尚未配置中外联动试点卡。</div>'}
    `;
  }

  function mapToolTabs(active) {
    return `
      <div class="actions no-print" style="margin-bottom:14px">
        <div class="segmented" role="tablist" aria-label="历史地图视图">
          <button type="button" class="${active === 'compare' ? 'active' : ''}" data-go="compare">中外同年对照</button>
          <button type="button" class="${active === 'atlas' ? 'active' : ''}" data-go="atlas">专题历史地图</button>
          <button type="button" class="${active === 'exchange' ? 'active' : ''}" data-go="exchange">中外联动卡</button>
        </div>
      </div>`;
  }

  function timelineBoardHref() {
    return location.pathname.includes('/private-data/')
      ? '../dist/world-timeline.html'
      : 'world-timeline.html';
  }

  function historyModeTabs(activeMode) {
    return `
      <div class="actions history-toolbar no-print">
        <div class="segmented" role="tablist" aria-label="世界史内容视图">
          <button type="button" class="${activeMode === 'board' ? 'active' : ''}" data-go="world-board">时间轴展板</button>
          <button type="button" class="${activeMode === 'coordinates' ? 'active' : ''}" data-go="history">坐标内容</button>
        </div>
        <a class="btn" href="${timelineBoardHref()}" target="_blank" rel="noopener">打印 / PDF 版</a>
      </div>`;
  }

  function historyView() {
    const period = D.worldHistory.periods.find(x => x.id === state.periodId) || D.worldHistory.periods[0];
    return `
      <div class="page-head">
        <h1>世界史坐标</h1>
        <p>来源底本：${esc(D.worldHistory.source.title)}；原始 PDF 不进入公开仓库。这里不把历史事件年表等同于设计史考点，而是补充设计现象背后的社会、技术和经济语境。</p>
        ${historyModeTabs('coordinates')}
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
          ${renderLensCards(period.lensNotes, { compact: true, title: '宏观解释视角（解释层 · 非年表结论）' })}
          <h3>关键时间点</h3>
          <div>${period.events.map(e => `
            <div class="timeline-event"><span class="year">${esc(e.year)}</span>${esc(e.label)}</div>
          `).join('')}</div>
        </section>
      </div>`;
  }

  function boardEventView(event, index) {
    const position = index % 2 === 0 ? 'above' : 'below';
    return `
      <li class="wb-node wb-${position}">
        <div class="wb-event-card">
          <div class="wb-event-year">${esc(event.year)}</div>
          <div class="wb-event-label">${esc(event.label)}</div>
        </div>
        <div class="wb-rail" aria-hidden="true"><span class="wb-dot"></span></div>
      </li>`;
  }

  function boardLaneView(lane) {
    return `
      <article class="wb-lane">
        <h3>${esc(lane.name)}</h3>
        <ul>${(lane.items || []).map(item => `<li>${esc(item)}</li>`).join('')}</ul>
      </article>`;
  }

  function boardPeriodView(period, index, total, sourceTitle) {
    const events = period.events || [];
    return `
      <section class="wb-page" id="wb-period-${esc(period.id)}" aria-labelledby="wb-title-${esc(period.id)}">
        <header class="wb-head">
          <div class="wb-title-block">
            <div class="wb-eyebrow">WORLD HISTORY × DESIGN CONTEXT · ${String(index + 1).padStart(2, '0')}/${String(total).padStart(2, '0')}</div>
            <div class="wb-title-row">
              <h2 id="wb-title-${esc(period.id)}">${esc(period.title)}</h2>
              <span class="wb-range">${esc(period.range)}</span>
            </div>
          </div>
          <p class="wb-summary">${esc(period.summary)}</p>
        </header>

        <div class="wb-timeline-block">
          <div class="wb-block-head">
            <h3>主线节点</h3>
            <span>上下交错仅用于避让；节点按历史叙事顺序排列，不代表等比例时间长度</span>
          </div>
          <div class="wb-axis-scroll">
            <ol class="wb-timeline" style="--nodes:${Math.max(events.length, 1)}" aria-label="${esc(period.title)}主线事件">
              <span class="wb-axis" aria-hidden="true"></span>
              ${events.map(boardEventView).join('')}
            </ol>
          </div>
        </div>

        <div class="wb-context">
          ${(period.lanes || []).map(boardLaneView).join('')}
          <article class="wb-lane wb-design">
            <h3>设计史连接</h3>
            <ul>${(period.designContext || []).map(item => `<li>${esc(item)}</li>`).join('')}</ul>
          </article>
        </div>
        ${period.lensNotes?.length ? `<div class="wb-lens-strip">${renderLensCards(period.lensNotes, { compact: true, title: '宏观解释视角（解释层 · 非年表结论）' })}</div>` : ''}

        <footer class="wb-foot">
          <span>资料结构：${esc(sourceTitle)}；年代保留“约”“世纪”等原始口径。</span>
          <span>${index + 1} / ${total}</span>
        </footer>
      </section>`;
  }

  function worldBoardView() {
    const sourceTitle = D.worldHistory.source.title;
    const periods = D.worldHistory.periods || [];
    return `
      <div class="page-head">
        <h1>世界史时间轴展板</h1>
        <p>归属“世界史坐标”的结构化展板，直接由 <code>world-history.json</code> 渲染；需要固定 1600×900 打印版式时再使用独立 PDF 构建页。</p>
        ${historyModeTabs('board')}
      </div>
      <div class="wb-stack">
        ${periods.map((period, index) => boardPeriodView(period, index, periods.length, sourceTitle)).join('')}
      </div>`;
  }

  const ART_AXIS_SHORT_NAMES = {
    'china-yangshao': '仰韶彩陶',
    'china-bronze': '商周青铜',
    'china-qin-han': '秦汉雕塑',
    'china-weijin': '魏晋书画',
    'world-egypt': '古埃及',
    'world-greece': '古希腊',
    'world-rome': '古罗马',
    'china-buddhist': '佛教艺术',
    'china-tang': '隋唐绘画',
    'china-song': '五代两宋',
    'world-byzantine': '拜占庭',
    'world-islamic': '伊斯兰',
    'world-romanesque-gothic': '罗马哥特',
    'china-yuan': '元代文人画',
    'china-ming-qing': '明清画派',
    'world-renaissance': '文艺复兴',
    'world-baroque-rococo': '巴洛克洛可可',
    'world-neoclassicism': '新古典主义',
    'china-haipai-lingnan': '海派岭南',
    'china-yuefenpai': '月份牌',
    'world-romantic-realism': '浪漫现实印象',
    'world-post-impression': '后印象派',
    'china-woodcut': '新兴木刻',
    'china-modernism': '中国现代主义',
    'world-avantgarde': '先锋派',
    'world-bauhaus': '构成与包豪斯',
    'world-dada-surrealism': '达达超现实',
    'china-socialist-realism': '新中国美术',
    'china-85-new-wave': '八五新潮',
    'china-contemporary': '当代多元',
    'world-abstract-pop': '抽象与波普',
    'world-postmodern-digital': '后现代数字'
  };

  function artView() {
    const mode = ['axis', 'scale', 'detail'].includes(state.artFrameworkMode) ? state.artFrameworkMode : 'axis';
    const region = state.artAxisRegion || 'compare';
    const modeDesc = {
      axis: '主干框架按六个时期分组，纯黑底白线标世界艺术、朱红线标中国艺术（切单地区时上下交错），看流派结构关系。',
      scale: '年代刻度按真实线性年份比例展开 32 条中外流派与文明条目，适合核对前后重叠年代与持续时长。',
      detail: '时期明细按六个时期分门类列出中国与世界代表作品、流派与「设计史连接」。'
    }[mode];
    return `
      <div class="page-head">
        <h1>艺术史框架</h1>
        <p>${modeDesc}</p>
      </div>
      <div class="fw-toolbar no-print">
        <div class="segmented" role="tablist" aria-label="艺术史框架视图">
          <button type="button" class="${mode === 'axis' ? 'active' : ''}" data-art-fw-mode="axis">主干框架</button>
          <button type="button" class="${mode === 'scale' ? 'active' : ''}" data-art-fw-mode="scale">年代刻度</button>
          <button type="button" class="${mode === 'detail' ? 'active' : ''}" data-art-fw-mode="detail">时期明细</button>
        </div>
        ${mode === 'axis' ? `
          <div class="segmented" role="tablist" aria-label="艺术脉络范围">
            <button type="button" class="${region === 'compare' ? 'active' : ''}" data-art-axis-region="compare">中外对照（上外下中）</button>
            <button type="button" class="${region === 'world' ? 'active' : ''}" data-art-axis-region="world">世界艺术</button>
            <button type="button" class="${region === 'china' ? 'active' : ''}" data-art-axis-region="china">中国艺术</button>
          </div>` : ''}
      </div>
      ${mode === 'axis' ? artAxisFrameworkView() : (mode === 'scale' ? artTimelineScaleView() : artDetailView())}`;
  }

  function artAxisLayout() {
    const periods = D.artHistory.periods || [];
    const allMovements = D.artTimeline?.movements || [];
    const region = state.artAxisRegion || 'compare';
    const focusPeriod = state.artAxisPeriod || 'all';
    const activePeriods = focusPeriod === 'all'
      ? periods
      : periods.filter(p => p.id === focusPeriod);

    const shortOf = m => ART_AXIS_SHORT_NAMES[m.id] || m.name;
    const leftPad = 44;
    const rightPad = 56;
    const axisY = 150;
    const H = 296;
    const minSlotW = 200;

    let cursorX = leftPad;
    const nodes = [];
    const boundaries = activePeriods.map(period => {
      const globalIndex = periods.findIndex(p => p.id === period.id);
      const regionItems = allMovements
        .filter(m => m.periodId === period.id)
        .filter(m => region === 'compare' ? true : (region === 'china' ? m.region === 'china' : m.region !== 'china'))
        .slice()
        .sort((a, b) => (a.startYear - b.startYear) || (a.endYear - b.endYear) || a.id.localeCompare(b.id));

      const topItems = [];
      const bottomItems = [];
      regionItems.forEach((m, idx) => {
        if (region === 'compare') {
          (m.region === 'china' ? bottomItems : topItems).push(m);
        } else {
          (idx % 2 === 0 ? topItems : bottomItems).push(m);
        }
      });

      const spanOf = str => Array.from(String(str || '')).reduce((w, ch) => w + (ch.charCodeAt(0) > 255 ? 14 : 8.2), 0);
      const maxTopLabelSpan = topItems.reduce((acc, m) => Math.max(acc, spanOf(shortOf(m))), 60);
      const maxBottomLabelSpan = bottomItems.reduce((acc, m) => Math.max(acc, spanOf(shortOf(m))), 60);
      const maxTopYearSpan = topItems.reduce((acc, m) => Math.max(acc, spanOf(m.yearLabel)), 50);
      const maxBottomYearSpan = bottomItems.reduce((acc, m) => Math.max(acc, spanOf(m.yearLabel)), 50);
      const gapTop = Math.max(96, maxTopLabelSpan + 30, maxTopYearSpan + 28);
      const gapBottom = Math.max(96, maxBottomLabelSpan + 30, maxBottomYearSpan + 28);
      const sideSpan = (k, gap) => (k > 1 ? (k - 1) * gap : 0) + 128;
      const slotW = Math.max(minSlotW, sideSpan(topItems.length, gapTop), sideSpan(bottomItems.length, gapBottom), 200);
      const startX = cursorX;
      const endX = startX + slotW;
      cursorX = endX;

      const emitSide = (items, gap, side) => {
        const span = (items.length - 1) * gap;
        const firstX = startX + (slotW - span) / 2;
        items.forEach((m, i) => {
          nodes.push({
            movement: m,
            shortName: shortOf(m),
            x: Math.round(firstX + i * gap),
            side,
            period
          });
        });
      };
      emitSide(topItems, gapTop, 'top');
      emitSide(bottomItems, gapBottom, 'bottom');
      return { period, globalIndex, startX, endX };
    });

    const axisW = cursorX - leftPad;
    const W = Math.round(leftPad + axisW + rightPad);
    return { nodes, boundaries, W, H, axisY, leftPad, rightPad };
  }

  function artAxisFrameworkView() {
    const periods = D.artHistory.periods || [];
    const phaseMap = new Map((D.artTimeline?.phases || []).map(p => [p.id, p]));
    const region = state.artAxisRegion || 'compare';
    const focusPeriod = state.artAxisPeriod || 'all';
    const fit = state.artAxisFit !== false;
    const layout = artAxisLayout();

    const visibleIds = new Set(layout.nodes.map(n => n.movement.id));
    let selected = (D.artTimeline?.movements || []).find(m => m.id === state.artAxisSelected);
    if (!selected || !visibleIds.has(selected.id)) {
      selected = layout.nodes[0]?.movement || null;
    }

    const selectedNode = selected ? layout.nodes.find(n => n.movement.id === selected.id) : null;
    const axisStartX = layout.leftPad - 24;
    const axisEndX = layout.W - 26;
    const selectedPeriod = selected ? periods.find(p => p.id === selected.periodId) : periods[0];

    const nodeSvg = node => {
      const isSel = selected && node.movement.id === selected.id;
      const isTop = node.side === 'top';
      const stemColor = isTop ? '#FFFFFF' : '#FF3B1F';
      const x = node.x;
      const yStart = isTop ? layout.axisY - 6 : layout.axisY + 76;
      const yEnd = isTop ? 76 : layout.axisY + 14;
      const tipY = isTop ? 68 : layout.axisY + 7;
      const baseY = isTop ? 79 : layout.axisY + 18;
      const yearY = isTop ? 56 : layout.axisY + 96;
      const labelY = isTop ? 38 : layout.axisY + 118;
      const yearColor = isSel ? '#FFFFFF' : (isTop ? '#A1A1AA' : '#FF6B52');
      const labelColor = isSel ? '#FF3B1F' : (isTop ? '#FFFFFF' : '#F4F4F5');
      return `
        <g class="art-axis-node${isSel ? ' selected' : ''}" data-art-node="${esc(node.movement.id)}" role="button" tabindex="0" aria-label="${esc(node.movement.name)}">
          <rect x="${x - 40}" y="${isTop ? 18 : layout.axisY + 4}" width="80" height="${isTop ? layout.axisY - 16 : 130}" fill="transparent"></rect>
          <title>${esc(node.movement.fullTitle || node.movement.name)}</title>
          <line x1="${x}" y1="${yStart}" x2="${x}" y2="${yEnd}" stroke="${stemColor}" stroke-width="${isSel ? 2.4 : 1.7}" stroke-linecap="round"></line>
          <polygon points="${x},${tipY} ${x - 4.5},${baseY} ${x + 4.5},${baseY}" fill="${stemColor}"></polygon>
          ${isSel ? `<rect x="${x - 4}" y="${layout.axisY - 4}" width="8" height="8" fill="#FF3B1F" stroke="#111111" stroke-width="1.5"></rect>` : `<circle cx="${x}" cy="${layout.axisY}" r="2.4" fill="${stemColor}"></circle>`}
          <text x="${x}" y="${yearY}" text-anchor="middle" font-size="12.5" fill="${yearColor}" font-weight="500">${esc(node.movement.yearLabel)}</text>
          <text x="${x}" y="${labelY}" text-anchor="middle" font-size="16" font-weight="${isSel ? '700' : '600'}" fill="${labelColor}">${esc(node.shortName)}</text>
        </g>`;
    };

    return `
      <section class="art-axis-wrap">
        <div class="art-stage-chips no-print" role="tablist" aria-label="按宏观时期聚焦时间轴">
          <button type="button" class="${focusPeriod === 'all' ? 'active' : ''}" data-art-axis-period="all">全部六期</button>
          ${periods.map((p, i) => `
            <button type="button" class="${focusPeriod === p.id ? 'active' : ''}" data-art-axis-period="${esc(p.id)}" title="${esc(p.range)}">
              <b>${String(i + 1).padStart(2, '0')}</b> ${esc(p.title)}
            </button>`).join('')}
        </div>

        <div class="art-axis-board">
          <div class="art-axis-board-head">
            <div class="art-axis-title-block">
              <span class="art-axis-kicker">ART HISTORY · 主干时间轴</span>
              <strong>${focusPeriod === 'all' ? '中外艺术史主干脉络' : esc(periods.find(p => p.id === focusPeriod)?.title || '')}</strong>
            </div>
            <div class="art-axis-board-tools no-print">
              <span class="art-axis-legend-item"><i class="lg-world"></i>世界 / 外国艺术</span>
              <span class="art-axis-legend-item"><i class="lg-china"></i>中国艺术</span>
              <span class="art-axis-legend-item"><i class="lg-dot"></i>当前定位</span>
              <button type="button" class="art-axis-fit-btn" data-art-axis-fit="1">${fit ? '切换原大滑动' : '适应页面宽度'}</button>
            </div>
          </div>

          <div class="art-axis-scroll${fit ? ' fit' : ''}" data-art-axis-scroll data-center-x="${selectedNode ? selectedNode.x : ''}" data-total-w="${layout.W}">
            <svg class="art-axis-svg" viewBox="0 0 ${layout.W} ${layout.H}" ${fit ? `style="max-width:${layout.W}px;margin:0 auto"` : `width="${layout.W}" height="${layout.H}"`} xmlns="http://www.w3.org/2000/svg" role="img" aria-label="艺术史主干交错时间轴">
              <defs>
                <marker id="artAxisArrowHead" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#FFFFFF"></path>
                </marker>
              </defs>
              ${layout.boundaries.map((b, idx) => `
                <g>
                  ${idx > 0 ? `<line x1="${b.startX}" y1="16" x2="${b.startX}" y2="${layout.H - 14}" stroke="#262626" stroke-width="1"></line>` : ''}
                  <text x="${b.startX + 10}" y="${layout.axisY - 14}" font-size="12" fill="#A1A1AA" font-weight="600">${String(b.globalIndex + 1).padStart(2, '0')}</text>
                </g>`).join('')}
              <line x1="${axisStartX}" y1="${layout.axisY}" x2="${axisEndX}" y2="${layout.axisY}" stroke="#FFFFFF" stroke-width="2.4" marker-end="url(#artAxisArrowHead)"></line>
              <text x="${axisStartX + 2}" y="${layout.axisY + 32}" font-size="13" fill="#A1A1AA" font-weight="500" letter-spacing="2">艺术史</text>
              ${layout.nodes.map(nodeSvg).join('')}
              ${selectedNode ? `
                <g class="art-axis-anchor">
                  <circle cx="${selectedNode.x}" cy="${layout.axisY}" r="11" fill="#111111" stroke="#FF3B1F" stroke-width="2.5"></circle>
                  <circle cx="${selectedNode.x}" cy="${layout.axisY}" r="4" fill="#FF3B1F"></circle>
                </g>` : ''}
            </svg>
          </div>
          <div class="art-axis-board-foot">六期按美术史归属分段（段宽随标签内容自适应） · 段内按起始年代升序（非线性年份比例） · 点击任意流派查看人物、作品与评价<br>口径说明：跨年长时段条目按教材主体归属归段，起止年份可能跨越段界（如佛教艺术约 4 世纪起、伊斯兰艺术延续至 18 世纪、明清与文艺复兴始于 15 世纪前后、欧洲先锋派 1905 年起、达达超现实延续至 1960s）；精确年代比例与重叠区间请切「年代刻度」核对。</div>
        </div>

        ${selected ? `
          <section class="card art-axis-detail" aria-live="polite">
            <div class="art-axis-detail-head">
              <div>
                <span class="pill ${selected.region === 'china' ? 'exam' : 'world'}">${selected.region === 'china' ? '中国艺术' : '世界艺术'}</span>
                <span class="pill">${esc(phaseMap.get(selected.phaseId)?.label || '')}</span>
                <h2>${esc(selected.name)} <span class="range">${esc(selected.yearLabel)}</span></h2>
              </div>
              <div class="actions no-print">
                <button type="button" class="btn" data-art-fw-open-period="${esc(selected.periodId)}">查看「${esc(selectedPeriod?.title || '')}」明细</button>
              </div>
            </div>
            <div class="art-axis-detail-grid">
              <div>
                <h4>代表人物</h4>
                <p>${esc((selected.people || []).join('、') || '—')}</p>
              </div>
              <div>
                <h4>代表作品 / 事件</h4>
                <p>${esc((selected.works || []).join('、') || '—')}</p>
              </div>
              <div>
                <h4>核心评价</h4>
                <ul>${(selected.evaluation || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
              </div>
            </div>
          </section>` : ''}

        <section class="art-era-overview">
          <div class="art-era-overview-head">
            <h2>六大时期阶段框架</h2>
            <span>连续编号 01–06 · 点击卡片查看门类、作品与「设计史连接」</span>
          </div>
          <div class="art-era-grid">
            ${periods.map((p, i) => {
              const pMovements = (D.artTimeline?.movements || []).filter(m => m.periodId === p.id);
              const cn = pMovements.filter(m => m.region === 'china').map(m => m.name);
              const wd = pMovements.filter(m => m.region !== 'china').map(m => m.name);
              return `
                <article class="art-era-card tone-${i % 6}">
                  <div class="art-era-card-top">
                    <span class="art-era-no">${String(i + 1).padStart(2, '0')}</span>
                    <span class="art-era-range">${esc(p.range)}</span>
                  </div>
                  <h3>${esc(p.title)}</h3>
                  <div class="art-era-phase">${esc(phaseMap.get(p.id)?.label || '')}</div>
                  <p>${esc(p.summary)}</p>
                  <div class="art-era-lines">
                    ${cn.length ? `<div><b>中国</b><span>${esc(cn.join(' · '))}</span></div>` : ''}
                    ${wd.length ? `<div><b>世界</b><span>${esc(wd.join(' · '))}</span></div>` : ''}
                  </div>
                  <div class="art-era-actions no-print">
                    <button type="button" class="btn sm" data-art-axis-focus-period="${esc(p.id)}">在轴上看本时期</button>
                    <button type="button" class="btn sm primary-ghost" data-art-fw-open-period="${esc(p.id)}">时期明细 →</button>
                  </div>
                </article>`;
            }).join('')}
          </div>
        </section>
      </section>`;
  }

  function artDetailView() {
    const periods = D.artHistory.periods || [];
    const period = periods.find(x => x.id === state.artPeriodId) || periods[0];
    return `
      <div class="split">
        <section class="card list">
          ${periods.map(x => `
            <button class="list-btn ${x.id === period.id ? 'active' : ''}" data-art-period="${x.id}">
              <strong>${esc(x.title)}</strong>
              <span class="range">${esc(x.range)}</span>
            </button>`).join('')}
        </section>
        <section class="card">
          <h2>${esc(period.title)} <span class="pill world">${esc(period.range)}</span></h2>
          <p>${esc(period.summary)}</p>
          <div class="art-grid">
            ${period.tracks.map(track => `
              <article class="art-track">
                <h3>${esc(track.name)}</h3>
                <h4>主要门类</h4>
                <div class="pill-row">${track.media.map(x => `<span class="pill">${esc(x)}</span>`).join('')}</div>
                <h4>风格与现象</h4>
                <ul>${track.movements.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
                <h4>代表作品 / 线索</h4>
                <div class="pill-row">${track.works.map(x => `<span class="pill exam">${esc(x)}</span>`).join('')}</div>
                <div class="design-box">
                  <strong>与设计史的连接</strong>
                  <ul>${track.designLinks.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
                </div>
              </article>`).join('')}
          </div>
        </section>
      </div>`;
  }

  function compareView() {
    const provider = D.atlas.compareProvider;
    const presets = D.atlas.compareYears || [];
    const fallbackYear = presets[0]?.year ?? 1500;
    const year = Number.isInteger(state.compareYear) ? state.compareYear : fallbackYear;
    const preset = presets.find(x => x.year === year);
    const urls = compareUrls(year);
    const frame = (title, url, hint) => `
      <section class="card compare-card">
        <div class="compare-head">
          <div>
            <h2>${esc(title)}</h2>
            <p>${esc(hint)}</p>
          </div>
          <a class="btn" href="${esc(url)}" target="_blank" rel="noreferrer">新窗口</a>
        </div>
        <div class="atlas-stage compare-stage">
          ${state.compareLoaded ? `
            <iframe class="atlas-frame compare-frame" src="${esc(url)}" title="${esc(title)} ${year}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
          ` : `
            <div class="atlas-placeholder">
              <strong>地图按需加载</strong>
              <p>点击“加载双图”后连接上游地图；也可以分别在新窗口打开。</p>
            </div>
          `}
        </div>
      </section>`;
    return `
      <div class="page-head">
        <h1>中外历史同年对照地图</h1>
        <p>选择关键年份，并排查看中国疆域沿革与世界政权格局。两侧地图来自同一上游项目的不同视图，边界、政权口径和数据精度并不完全相同。</p>
        ${mapToolTabs('compare')}
      </div>
      <div class="notice">
        <strong>${esc(provider.name)}</strong><br>
        ${esc(provider.license)}<br>
        ${esc(provider.integration)}
      </div>
      <section class="card compare-controls">
        <div class="compare-presets">
          ${presets.map(x => `
            <button class="btn ${x.year === year ? 'primary' : ''}" data-compare-year="${x.year}">${esc(x.label)}</button>
          `).join('')}
        </div>
        <div class="compare-manual">
          <label for="compareYearInput">年份</label>
          <input id="compareYearInput" type="number" min="-3400" max="2024" value="${year}">
          <button class="btn" data-compare-apply>应用</button>
          <button class="btn primary" data-compare-load>${state.compareLoaded ? '刷新双图' : '加载双图'}</button>
        </div>
        <div class="compare-hints">
          <span><strong>中国：</strong>${esc(preset?.chinaHint || '可输入公元前年份，负数表示公元前。')}</span>
          <span><strong>世界：</strong>${esc(preset?.worldHint || '世界视图覆盖公元前 3400 年至 2024 年。')}</span>
        </div>
      </section>
      <div class="compare-grid">
        ${frame('中国历史地图', urls.china, preset?.chinaHint || '江山时序中国疆域、朝代和历史地理视图。')}
        ${frame('世界历史地图', urls.world, preset?.worldHint || '全球政权、区域和时间轴视图。')}
      </div>`;
  }

  function atlasView() {
    const scope = state.atlasScope === 'world' ? 'world' : 'china';
    const chinaLinks = D.atlas.links.map(x => ({ ...x, map: 'china' }));
    const worldLinks = (D.atlas.worldLinks || []).map(x => ({ ...x, map: 'world' }));
    const links = scope === 'world' ? worldLinks : chinaLinks;
    const provider = scope === 'world' ? D.atlas.worldProvider : D.atlas.provider;
    const link = links.find(x => x.id === state.atlasId) || links[0];
    const fullUrl = atlasUrl(link, false);
    const embedUrl = atlasUrl(link, true);
    const intro = scope === 'world'
      ? '把六个世界史阶段定位到江山时序全球疆域时间轴；世界视图按年份展示政权、区域和全球格局，不提供中国视图的地点、事件和人物路线参数。'
      : '把中国设计史时期定位到江山时序的疆域、城市、事件和人物路线。地图由上游站点渲染，当前仓库只维护设计史专题与地图参数的映射。';
    return `
      <div class="page-head">
        <h1>专题历史地图</h1>
        <p>${intro}</p>
        ${mapToolTabs('atlas')}
      </div>
      <div class="segmented" role="tablist" aria-label="地图范围">
        <button type="button" class="${scope === 'china' ? 'active' : ''}" data-atlas-scope="china">中国史地图</button>
        <button type="button" class="${scope === 'world' ? 'active' : ''}" data-atlas-scope="world">世界史地图</button>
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
          ${links.map(x => `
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

  function frameworkPanoramaConfig(subject) {
    const configured = D.framework.panorama?.[subject.id];
    if (configured?.phases?.length) return configured;

    const chunkSize = subject.id === 'china' ? 3 : 2;
    const phases = [];
    for (let i = 0; i < subject.units.length; i += chunkSize) {
      const unitIndexes = subject.units.slice(i, i + chunkSize).map((_, offset) => i + offset);
      phases.push({
        title: `第 ${i + 1}–${Math.min(i + chunkSize, subject.units.length)} 单元`,
        subtitle: '',
        period: '',
        unitIndexes,
        tone: ['blue', 'purple', 'amber', 'cyan', 'green'][phases.length % 5]
      });
    }
    return {
      eyebrow: '知识框架长图',
      title: subject.name,
      subtitle: '',
      mainLine: '',
      phases,
      timelineIds: [],
      focusIds: []
    };
  }

  function frameworkPanoramaView(subject) {
    const config = frameworkPanoramaConfig(subject);
    const styleItems = subject.id === 'world' ? (D.framework.styleAxis?.items || []) : [];
    const timelineItems = styleItems;
    const focusIds = ['crafts', 'bauhaus', 'streamline', 'swiss', 'memphis', 'digital'];
    const focusItems = focusIds.map(id => styleItems.find(s => s.id === id)).filter(Boolean);
    const panoramaSubtitle = config.subtitle || config.baseSubtitle || '';

    let unitOrder = 0;
    const renderUnitCard = (unit, order) => {
      const node = frameworkUnitItem(unit);
      return `
        <li class="fw-step">
          <span class="fw-step-no">${String(order).padStart(2, '0')}</span>
          <article class="fw-pano-card">
            <h4>${esc(node.title)}</h4>
            ${node.detail ? `<p>${esc(node.detail)}</p>` : ''}
            ${node.children?.length ? `<ul>${node.children.map(child => `<li>${esc(child)}</li>`).join('')}</ul>` : ''}
          </article>
        </li>`;
    };

    return `
      <section class="fw-panorama" aria-label="${esc(config.title)}">
        <header class="fw-pano-head">
          <div class="fw-pano-eyebrow">${esc(config.eyebrow || '知识框架长图')}</div>
          <h2>${esc(config.title || subject.name)}</h2>
          <p>${esc(panoramaSubtitle)}</p>
        </header>

        <div class="fw-pano-root">${esc(subject.name)}</div>

        <div class="fw-eras">
          ${config.phases.map((phase, phaseIndex) => {
            const startOrder = unitOrder + 1;
            const cards = phase.unitIndexes.map(index => {
              const unit = subject.units[index];
              if (!unit) return '';
              unitOrder += 1;
              return renderUnitCard(unit, unitOrder);
            }).join('');
            return `
              <section class="fw-era tone-${esc(phase.tone || 'blue')}">
                <aside class="fw-era-aside">
                  <span class="fw-era-index">阶段 ${String(phaseIndex + 1).padStart(2, '0')} · ${startOrder}–${String(unitOrder).padStart(2, '0')}</span>
                  <h3>${esc(phase.title)}</h3>
                  ${phase.period ? `<div class="fw-era-period">${esc(phase.period)}</div>` : ''}
                  ${phase.subtitle ? `<p>${esc(phase.subtitle)}</p>` : ''}
                </aside>
                <ol class="fw-era-grid">${cards}</ol>
              </section>`;
          }).join('')}
        </div>

        ${timelineItems.length ? `
          <section class="fw-pano-rail-wrap">
            <div class="fw-section-title">十六种风格时间轨道（点击色点跳到风格时间轴）</div>
            <div class="fw-pano-rail" aria-label="风格时间轨道">
              ${timelineItems.map(item => `
                <button type="button" class="fw-rail-item fw-rail-btn no-print" data-list-style="${esc(item.id)}" title="在风格时间轴中查看${esc(item.name)}">
                  <i style="background:${esc(item.color)}"></i>
                  <b>${esc(item.yearLabel)}</b>
                  <span>${esc(item.shortName)}</span>
                </button>
              `).join('')}
            </div>
          </section>` : ''}

        ${focusItems.length ? `
          <section class="fw-pano-focus">
            <div class="fw-section-title">重点流派 / 运动深展（公开风格轴数据）</div>
            <div class="fw-focus-grid">
              ${focusItems.map(item => `
                <article class="fw-focus-card">
                  <h4>${esc(item.name)}</h4>
                  <div class="fw-focus-year">${esc(item.yearLabel)} · ${esc(item.region)}</div>
                  <p><b>人物：</b>${esc((item.people || []).slice(0, 3).join('、'))}</p>
                  <p><b>作品/事件：</b>${esc((item.works || []).slice(0, 3).join('；'))}</p>
                  <p><b>考点：</b>${esc((item.notes || []).slice(0, 2).join('；'))}</p>
                  <button type="button" class="btn sm no-print" data-list-style="${esc(item.id)}">在风格时间轴查看 →</button>
                </article>
              `).join('')}
            </div>
          </section>` : ''}

        ${config.mainLine ? `
          <section class="fw-pano-line">
            <span>一句话主线</span>
            <p>${esc(config.mainLine)}</p>
          </section>` : ''}

        <section class="fw-pano-types">
          <div class="fw-section-title">题型与答题骨架</div>
          <div class="fw-type-grid">
            ${D.framework.questionTypes.map(t => `
              <article>
                <h4>${esc(t.name)}</h4>
                <p>${esc(t.skeleton)}</p>
              </article>
            `).join('')}
          </div>
        </section>

        <footer class="fw-pano-footer">
          数据来源：design-framework.json（全部来自公开数据）；仅作学习整理，节点表述以教材和课程大纲为准。
        </footer>
      </section>`;
  }

  function frameworkListView(subject) {
    const styleItems = D.framework.styleAxis?.items || [];
    return `
      <section class="card fw-chapter-panel">
        <div class="fw-list-summary">
          <div>
            <h2>${esc(subject.name)}</h2>
            <p>共 ${subject.units.length} 个单元 · 按历史先后连续编号 01–${String(subject.units.length).padStart(2, '0')} · 每单元含核心线索、年代坐标与要点拆解</p>
          </div>
          ${subject.id === 'world' ? `
            <div class="actions no-print">
              <button type="button" class="btn" data-framework-mode="styles">在风格时间轴上看流派</button>
            </div>` : ''}
        </div>
        <div class="fw-chapter-list">
          ${subject.units.map((raw, idx) => {
            const unit = typeof raw === 'string' ? { title: raw, detail: '', children: [] } : raw;
            const sLinks = (unit.styleIds || []).map(id => styleItems.find(s => s.id === id)).filter(Boolean);
            return `
              <article id="fw-list-unit-${idx}" class="fw-chapter-card${state.frameworkHighlightIndex === idx ? ' fw-unit-highlight' : ''}">
                <div class="fw-chapter-no">${String(idx + 1).padStart(2, '0')}</div>
                <div class="fw-chapter-body">
                  <div class="fw-chapter-head">
                    <h3>${esc(unit.title || '')}</h3>
                    ${unit.period ? `<span class="pill fw-period-pill">${esc(unit.period)}</span>` : ''}
                  </div>
                  ${unit.detail ? `<p class="fw-chapter-detail">${esc(unit.detail)}</p>` : ''}
                  ${unit.children?.length ? `<ul class="fw-chapter-points">${unit.children.map(child => `<li>${esc(child)}</li>`).join('')}</ul>` : ''}
                  ${sLinks.length ? `
                    <div class="fw-chapter-styles no-print">
                      <span>时间轴对应风格：</span>
                      ${sLinks.map(s => `
                        <button type="button" class="fw-style-chip" data-list-style="${esc(s.id)}">
                          <i style="background:${esc(s.color)}"></i>${esc(s.shortName)}
                        </button>`).join('')}
                    </div>` : ''}
                </div>
              </article>`;
          }).join('')}
        </div>
      </section>
      <section class="card">
        <h2>题型与答题骨架</h2>
        <div class="grid cols-2">
          ${D.framework.questionTypes.map(t => `
            <div class="answer"><h4>${esc(t.name)}</h4><p>${esc(t.skeleton)}</p></div>
          `).join('')}
        </div>
      </section>`;
  }

  function designStyleAxisView() {
    const cfg = D.framework.styleAxis || { items: [] };
    const items = cfg.items || [];
    if (!items.length) return '<section class="card"><p>风格时间轴数据尚未配置。</p></section>';

    const fit = state.designStyleFit !== false;
    const slotGap = 94;
    const leftPad = 82;
    const rightPad = 108;
    const axisY = 108;
    const H = 286;
    const W = leftPad + (items.length - 1) * slotGap + rightPad;

    let selected = items.find(it => it.id === state.designStyleSelected) || items[5] || items[0];
    const linkedMovement = movementForStyle(selected.id);

    const bands = [
      { from: 0, to: 5, label: '01 现代设计酝酿与先锋' },
      { from: 6, to: 9, label: '02 工业成熟与战后现代' },
      { from: 10, to: 15, label: '03 消费反叛与当代多元' }
    ];

    const nodesSvg = items.map((it, i) => {
      const x = leftPad + i * slotGap;
      const isSel = it.id === selected.id;
      const row2 = i % 2 === 1;
      const yLabel = row2 ? axisY + 118 : axisY + 68;
      const yStemEnd = yLabel - 16;
      const gid = `dsGlow-${i}`;
      return `
        <defs>
          <radialGradient id="${gid}" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="${esc(it.color)}" stop-opacity="${isSel ? '0.9' : '0.62'}"></stop>
            <stop offset="45%" stop-color="${esc(it.color)}" stop-opacity="${isSel ? '0.42' : '0.26'}"></stop>
            <stop offset="100%" stop-color="${esc(it.color)}" stop-opacity="0"></stop>
          </radialGradient>
        </defs>
        <g class="ds-node${isSel ? ' selected' : ''}" data-style-node="${esc(it.id)}" role="button" tabindex="0" aria-label="${esc(it.name)}">
          <rect x="${x - slotGap / 2 + 1}" y="${axisY - 40}" width="${slotGap - 2}" height="${axisY - 40 > 0 ? (row2 ? axisY + 134 - (axisY - 40) : axisY + 84 - (axisY - 40)) : 170}" fill="transparent"></rect>
          <title>${esc(it.name)}（${esc(it.range)}）</title>
          <circle cx="${x}" cy="${axisY}" r="${isSel ? 44 : 32}" fill="url(#${gid})"></circle>
          ${isSel ? `<circle cx="${x}" cy="${axisY}" r="15" fill="none" stroke="#ffffff" stroke-width="1.6" stroke-opacity="0.9"></circle>` : ''}
          <circle cx="${x}" cy="${axisY}" r="10" fill="${esc(it.color)}"></circle>
          <circle cx="${x}" cy="${axisY}" r="4.2" fill="#0d1016"></circle>
          <text x="${x}" y="${axisY - 26}" text-anchor="middle" font-size="12.5" font-weight="600" fill="${isSel ? '#ffd3c2' : '#d4dce8'}">${esc(it.yearLabel)}</text>
          <line x1="${x}" y1="${axisY + 12}" x2="${x}" y2="${yStemEnd}" stroke="${isSel ? '#ffab8f' : '#7d8898'}" stroke-width="${isSel ? 1.9 : 1.2}"></line>
          <text x="${x}" y="${yLabel}" text-anchor="middle" font-size="16" font-weight="${isSel ? '700' : '600'}" fill="${isSel ? '#ffc4ae' : '#eef1f6'}">${esc(it.shortName)}</text>
        </g>`;
    }).join('');

    const axisStart = leftPad - 52;
    const axisEnd = W - 32;
    const bandsSvg = bands.map(b => {
      const bx1 = leftPad + b.from * slotGap - slotGap / 2 + 8;
      const bx2 = leftPad + b.to * slotGap + slotGap / 2 - 8;
      const cx = (bx1 + bx2) / 2;
      return `
        <line x1="${bx1}" y1="${axisY + 145}" x2="${bx2}" y2="${axisY + 145}" stroke="rgba(255,255,255,0.14)" stroke-width="1"></line>
        <text x="${cx}" y="${axisY + 162}" text-anchor="middle" font-size="11.5" fill="#8c97a8" font-weight="600">${esc(b.label)}</text>`;
    }).join('');

    return `
      <section class="ds-axis-wrap">
        <div class="ds-axis-board">
          <div class="ds-axis-board-head">
            <div>
              <span class="ds-axis-kicker">${esc(cfg.eyebrow || 'WORLD MODERN DESIGN')}</span>
              <strong class="ds-axis-title">${esc(cfg.title || '十六种风格 · 一条主干轴')}</strong>
              <span class="ds-axis-sub">${esc(cfg.subtitle || '')}</span>
            </div>
            <div class="ds-axis-tools no-print">
              <button type="button" class="ds-fit-btn" data-style-fit="1">${fit ? '切换原大滑动' : '适应页面宽度'}</button>
            </div>
          </div>
          <div class="ds-axis-scroll${fit ? ' fit' : ''}">
            <svg class="ds-axis-svg" viewBox="0 0 ${W} ${H}" ${fit ? '' : `width="${W}" height="${H}"`} style="${fit ? '' : `min-width:${W}px`}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="世界现代设计十六种风格主干时间轴">
              <defs>
                <marker id="dsAxisArrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
                  <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#aeb8c7"></path>
                </marker>
              </defs>
              <line x1="${axisStart}" y1="${axisY}" x2="${axisEnd}" y2="${axisY}" stroke="rgba(214,222,235,0.6)" stroke-width="2" marker-end="url(#dsAxisArrow)"></line>
              ${nodesSvg}
              ${bandsSvg}
            </svg>
          </div>
          <p class="ds-axis-caption">${esc(cfg.summary || '')}</p>
        </div>

        <section class="card ds-detail" style="border-left-color:${esc(selected.color)}" aria-live="polite">
          <div class="ds-detail-head">
            <div>
              <div class="ds-detail-meta">
                <span class="ds-color-chip"><i style="background:${esc(selected.color)}"></i>${esc(selected.shortName)}</span>
                <span class="pill">${esc(selected.range)}</span>
                <span class="pill">${esc(selected.region)}</span>
              </div>
              <h2>${esc(selected.name)}</h2>
            </div>
            <div class="actions no-print">
              <button type="button" class="btn" data-style-jump-unit="${selected.unitIndex}">跳到对应框架单元</button>
              ${linkedMovement ? `<button type="button" class="btn" data-style-jump-movement="${esc(linkedMovement.id)}" title="${selected.id === linkedMovement.id ? `同 slug 互认（${esc(selected.id)}）` : `slug 别名互认（${esc(linkedMovement.id)} ↔ ${esc(selected.id)}）`}">运动年表对应条目：${esc(linkedMovement.name)}</button>` : ''}
              <button type="button" class="btn" data-framework-mode="panorama">查看全景长图</button>
            </div>
          </div>
          <div class="ds-visual-block">
            <div class="ds-palette-bar">${selected.palette.map(c => `<span style="background:${esc(c)}" title="${esc(c)}"></span>`).join('')}</div>
            <div class="ds-palette-hexes">${selected.palette.map(c => `<code>${esc(c)}</code>`).join('')}</div>
            <div class="ds-visual-tags">${selected.visual.map(v => `<span class="ds-visual-tag">${esc(v)}</span>`).join('')}</div>
          </div>
          <div class="ds-detail-grid">
            <div>
              <h4>代表人物 / 机构</h4>
              <p>${esc(selected.people.join('、'))}</p>
            </div>
            <div>
              <h4>代表作品与事件</h4>
              <ul>${selected.works.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
            </div>
            <div>
              <h4>核心评价与考点提醒</h4>
              <ul>${selected.notes.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
            </div>
          </div>
        </section>

        ${cfg.driverNote ? `
        <section class="card ds-driver-note" data-lens="${esc(cfg.driverNote.lens || '')}">
          <span class="lens-tag">${esc(LENS_BADGE_LABEL[cfg.driverNote.lens] || '解释视角 · 非考点')}</span>
          <h3>${esc(cfg.driverNote.title)}</h3>
          <p class="ds-driver-text">${esc(cfg.driverNote.text)}</p>
          <ul class="ds-driver-points">${(cfg.driverNote.points || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
          ${cfg.driverNote.caveat ? `<p class="ds-driver-caveat">${esc(cfg.driverNote.caveat)}</p>` : ''}
          ${cfg.driverNote.sourceNote ? `<p class="lens-driver-source">${esc(cfg.driverNote.sourceNote)}</p>` : ''}
        </section>` : ''}

        <section class="ds-grid-section">
          <div class="art-era-overview-head">
            <h2>十六种风格 · 视觉速查色卡</h2>
            <span>点击任意卡片定位到上方主轴与详情</span>
          </div>
          <div class="ds-style-grid">
            ${items.map((it, i) => `
              <article class="ds-style-card${it.id === selected.id ? ' active' : ''}" data-style-card="${esc(it.id)}" role="button" tabindex="0" style="${it.id === selected.id ? `border-color:${esc(it.color)}` : ''}">
                <div class="ds-card-top">
                  <span class="ds-card-dot" style="background:${esc(it.color)}"></span>
                  <span class="ds-card-year">${esc(it.yearLabel)}</span>
                  <span class="ds-card-idx">${String(i + 1).padStart(2, '0')}</span>
                </div>
                <h3>${esc(it.shortName)}</h3>
                <div class="ds-mini-palette">${it.palette.map(c => `<i style="background:${esc(c)}"></i>`).join('')}</div>
                <p class="ds-card-visual">${esc(it.visual.join(' · '))}</p>
                <p class="ds-card-people">${esc(it.people.slice(0, 2).join('、'))}</p>
              </article>`).join('')}
          </div>
        </section>
      </section>`;
  }

  function frameworkView() {
    const subject = D.framework.subjects.find(x => x.id === state.subject) || D.framework.subjects[0];
    const hasMovements = (MOVEMENT_TIMELINE.movements || []).length > 0;
    let mode = state.frameworkMode || 'panorama';
    if (mode === 'movements' && !hasMovements) mode = 'panorama';
    const isStyles = mode === 'styles' && subject.id === 'world';
    const isMovements = mode === 'movements' && hasMovements && subject.id === 'world';
    const isList = mode === 'list';
    return `
      <div class="page-head">
        <h1>中外设计史框架</h1>
        <p>按历史线索组织中国工艺美术史与世界现代设计史；设计学理论、方法与批评见独立的「设计学概论」模块。世界现代设计史支持风格时间轴、全景长图、列表框架与运动年表四种视角。</p>
      </div>
      <div class="fw-toolbar no-print">
        <div class="segmented">
          ${D.framework.subjects.map(x => `<button class="${x.id === subject.id ? 'active' : ''}" data-subject="${x.id}">${esc(x.name.split(' / ')[0])}</button>`).join('')}
        </div>
        <div class="segmented">
          <button class="${isStyles ? 'active' : ''}" data-framework-mode="styles">风格时间轴</button>
          <button class="${!isStyles && !isList && !isMovements ? 'active' : ''}" data-framework-mode="panorama">全景长图</button>
          <button class="${isList ? 'active' : ''}" data-framework-mode="list">列表框架</button>
          ${hasMovements ? `<button class="${isMovements ? 'active' : ''}" data-framework-mode="movements">运动年表</button>` : ''}
        </div>
      </div>
      ${isMovements ? designMovementsView() : (isStyles ? designStyleAxisView() : (isList ? frameworkListView(subject) : frameworkPanoramaView(subject)))}`;
  }

  function choiceBody(q, r) {
    const answered = Number.isInteger(r.choice);
    const explanation = q.reviewStatus === 'needs_structural_split'
      ? '该题原始解析粘连了后续题目，需回底本拆分校对。'
      : (q.explanation || q.answerText || '');
    return `
      <div class="options">
        ${q.options.map((opt, i) => {
          let cls = 'option';
          if (answered && i === q.answerIndex) cls += ' correct';
          if (answered && i === r.choice && i !== q.answerIndex) cls += ' wrong';
          return `<button class="${cls}" data-choice="${i}" ${answered ? 'disabled' : ''}>${String.fromCharCode(65 + i)}. ${esc(opt)}</button>`;
        }).join('')}
      </div>
      ${answered ? `<div class="answer"><h4>解析</h4><div>${longText(explanation)}</div></div>` : ''}`;
  }

  function subjectiveBody(q, r) {
    const a = q.answer || {};
    const freeAnswer = q.answerText || a.summary || '';
    return `
      <div class="actions">
        <button class="btn" data-reveal="${q.id}">${r.revealed ? '收起参考答案' : '展开参考答案'}</button>
      </div>
      ${r.revealed ? `
        <div class="answer">
          ${freeAnswer ? `<div class="ans-rich">${formatAnswerHtml(freeAnswer)}</div>` : ''}
          ${a.points ? `<h4>得分点</h4><ul>${a.points.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}
          ${a.examples ? `<h4>案例/作品</h4><div class="pill-row">${a.examples.map(x => `<span class="pill exam">${esc(x)}</span>`).join('')}</div>` : ''}
          ${q.explanation ? `<h4>解析</h4><div class="ans-rich">${formatAnswerHtml(q.explanation)}</div>` : ''}
        </div>` : ''}
      <div class="rate-row">
        ${[['0', '没记住'], ['1', '有印象'], ['2', '能列要点'], ['3', '可完整作答']].map(([v, label]) => `
          <button class="rate-btn ${r.rating === Number(v) ? 'active' : ''}" data-rate="${v}">${label}</button>
        `).join('')}
      </div>`;
  }

  function practiceExamView() {
    const counts = QUESTIONS.reduce((acc, q) => {
      acc[q.type] = (acc[q.type] || 0) + 1;
      return acc;
    }, {});
    const filterTypes = ['all', ...D.framework.questionTypes.map(x => x.id).filter(id => counts[id])];
    Object.keys(counts).forEach(id => {
      if (!filterTypes.includes(id)) filterTypes.push(id);
    });
    const randomPool = Array.isArray(state.examRandomIds)
      ? state.examRandomIds.map(id => QUESTION_BY_ID.get(id)).filter(Boolean)
      : null;
    const visibleQuestions = randomPool
      ? randomPool
      : (state.examType === 'all' ? QUESTIONS : QUESTIONS.filter(q => q.type === state.examType));

    const pill = (text, cls = '') => text
      ? `<span class="pill ${cls}">${esc(text)}</span>`
      : '';

    return `
      <div class="page-head">
        <h1>题库自测</h1>
        <p>共 ${QUESTIONS.length} 题（名词解释、填空、简答、论述与选择题去重合并，附底本页码溯源）；自动解析题目标注「解析待校对」供核对，学习进度保存在当前浏览器。</p>
      </div>
      <div class="exam-toolbar no-print">
        ${examModeSwitch()}
        ${examResourceButtons()}
      </div>
      ${randomPool ? `
        <div class="f-banner ok qb-random-banner">
          <span>随机抽题练习 · 本次抽取 ${visibleQuestions.length} 题，作答与评分照常保存到本机进度。</span>
          <button type="button" class="btn qb-banner-btn" data-qb-exit-random>退出随机，返回紧凑列表</button>
        </div>` : `
        <div class="segmented exam-filters">
          ${filterTypes.map(id => `
            <button class="${state.examType === id ? 'active' : ''}" data-qtype="${esc(id)}">
              ${id === 'all' ? `全部 ${QUESTIONS.length}` : `${typeName(id)} ${counts[id] || 0}`}
            </button>`).join('')}
        </div>`}
      ${visibleQuestions.map(q => {
        const r = responseOf(q.id);
        const subjectName = q.subject === 'china'
          ? '中国工艺美术史'
          : q.subject === 'theory'
            ? '设计概论'
            : q.subject === 'world' ? '世界现代设计史' : '';
        const meta = [
          typeName(q.type),
          subjectName,
          q.periodId ? periodName(q.periodId) : '',
          q.chapter || '',
          sourceLabel(q),
          ...(q.examRefs || []).slice(0, 2),
          q.reviewStatus === 'needs_proofread' ? '解析待校对' : ''
        ];
        return `
          <section class="card q-card ${esc(q.type)}" data-qid="${esc(q.id)}">
            <div class="q-head">
              <div>
                <div class="q-title">${questionHtml(q)}</div>
                <div class="pill-row">
                  ${meta.filter(Boolean).map((x, i) => pill(x, i === 0 ? 'exam' : '')).join('')}
                  ${(q.tags || []).map(t => pill(t)).join('')}
                </div>
              </div>
            </div>
            ${q.type === 'choice' && Number.isInteger(q.answerIndex) ? choiceBody(q, r) : subjectiveBody(q, r)}
          </section>`;
      }).join('')}`;
  }

  const EXAM_SECTION_ORDER = ['choice', 'fill', 'tf', 'term', 'short', 'essay', 'material'];
  const EXAM_SECTION_FALLBACK = {
    choice: '选择题',
    fill: '填空题',
    tf: '判断题',
    term: '名词解释',
    short: '简答题',
    essay: '论述题',
    material: '材料分析题'
  };
  const CN_NUMBERS = ['一', '二', '三', '四', '五', '六', '七', '八', '九', '十'];

  function examSubjectName(q) {
    return q.subject === 'china'
      ? '中国工艺美术史'
      : q.subject === 'theory'
        ? '设计概论'
        : q.subject === 'world' ? '世界现代设计史' : '设计史论';
  }

  function examSections(questions) {
    const map = new Map();
    questions.forEach(q => {
      if (!map.has(q.type)) map.set(q.type, []);
      map.get(q.type).push(q);
    });
    const orderedKeys = [
      ...EXAM_SECTION_ORDER.filter(id => map.has(id)),
      ...[...map.keys()].filter(id => !EXAM_SECTION_ORDER.includes(id))
    ];
    return orderedKeys.map((id, index) => ({
      id,
      index,
      name: EXAM_SECTION_FALLBACK[id] || typeName(id),
      questions: map.get(id)
    }));
  }

  function paperAnswer(q, revealed) {
    if (!revealed) {
      return `<button class="btn paper-reveal" data-reveal="${esc(q.id)}">显示参考答案</button>`;
    }
    const choiceAnswer = Number.isInteger(q.answerIndex)
      ? String.fromCharCode(65 + q.answerIndex)
      : '';
    const rawAnswer = q.answerText || q.answer?.summary || '';
    const answerOnlyKey = /^[A-D]+[．.。、]?$/.test(String(rawAnswer).trim());
    const structuralBlocked = q.reviewStatus === 'needs_structural_split';
    const body = structuralBlocked
      ? ''
      : q.type === 'choice'
        ? (q.explanation || (!answerOnlyKey ? rawAnswer : '') || '')
        : (rawAnswer || q.explanation || '');
    return `
      <div class="paper-answer">
        <div class="paper-answer-head">参考答案</div>
        ${choiceAnswer ? `<p class="paper-choice-key"><strong>${choiceAnswer}</strong></p>` : ''}
        ${body ? `<div class="paper-answer-text ans-rich">${formatAnswerHtml(body)}</div>` : ''}
        ${structuralBlocked ? `<p class="paper-warning">这条记录的原始解析粘连了后续题目，构建层未强行拆分；当前不展示粘连正文，需回底本页码校对。</p>` : ''}
        ${q.answerKeyBlob && !structuralBlocked ? `<p class="paper-warning">原始答案键：${esc(q.answerKeyBlob)}。该记录疑似把多题答案/解析粘连在一起，需回原卷拆分。</p>` : ''}
      </div>`;
  }

  function paperQuestion(q, number, forceAnswers) {
    const r = responseOf(q.id);
    const revealed = forceAnswers || r.revealed;
    const options = q.options || [];
    const longOptions = options.some(opt => String(opt).length > 24);
    const refs = (q.examRefs || []).filter(Boolean);
    const sourceText = sourceLabel(q);
    const proofBits = [];
    if (q.chapter) proofBits.push(q.chapter);
    if (q.correctionCount) proofBits.push(`构建层校词 ${q.correctionCount} 处`);
    if (q.fillBlankLoss) {
      proofBits.push((q.fillRepairCodes || []).includes('ocr-geometry-slots')
        ? '已按 OCR 文字坐标间隙补示填空位，需核对底本'
        : 'OCR 未识别填空横线，空位按句式补示，需核对底本');
    }
    if ((q.answerRepairCodes || []).includes('colon-separator-to-semicolon')) {
      proofBits.push('答案并列分隔符已按填空答案格式规整');
    }
    if (q.reviewStatus === 'needs_structural_split') proofBits.push('结构待拆分');
    else if (q.reviewStatus === 'source_rebuilt') proofBits.push('已按底本文本重建');
    else if (q.reviewStatus === 'needs_proofread') proofBits.push('解析待校对');

    return `
      <article class="paper-q" data-qid="${esc(q.id)}">
        <span class="paper-q-no">${number}.</span>
        <div class="paper-q-body">
          <div class="paper-q-text">${questionHtml(q)}</div>
          ${refs.length ? `<div class="paper-exam-ref">（${refs.map(x => esc(x)).join('；')}）</div>` : ''}
          ${options.length ? `
            <ol class="paper-options ${longOptions ? 'is-long' : ''}">
              ${options.map((opt, i) => `<li><span class="opt-key">${String.fromCharCode(65 + i)}.</span><span>${longText(opt)}</span></li>`).join('')}
            </ol>` : ''}
          ${sourceText ? `<div class="paper-source no-print">底本出处：${esc(sourceText)}</div>` : ''}
          ${proofBits.length ? `<div class="paper-proof no-print">${proofBits.map(x => esc(x)).join(' · ')}</div>` : ''}
          ${paperAnswer(q, revealed)}
        </div>
      </article>`;
  }

  function examModeSwitch() {
    return `
      <div class="segmented" role="tablist" aria-label="题库模式">
        <button type="button" class="${state.examMode === 'list' ? 'active' : ''}" data-exam-mode="list">紧凑列表</button>
        <button type="button" class="${state.examMode === 'practice' ? 'active' : ''}" data-exam-mode="practice">自测卡片</button>
        <button type="button" class="${state.examMode === 'paper' ? 'active' : ''}" data-exam-mode="paper">试卷模式</button>
      </div>`;
  }

  function paperExamView(visibleQuestions, counts, filterTypes) {
    const sections = examSections(visibleQuestions);
    const scopeName = state.examType === 'all'
      ? '设计史论综合练习'
      : `${typeName(state.examType)}专项练习`;
    const answerMode = state.examAnswers;
    return `
      <div class="page-head exam-page-head">
        <h1>题库自测</h1>
        <p>试卷模式：按连续题号、题型分区和选项排版组织；答案默认隐藏，可逐题展开或切换为答案卷。</p>
      </div>
      <div class="exam-toolbar no-print">
        ${examModeSwitch()}
        ${examResourceButtons()}
        <div class="segmented">
          <button class="${!answerMode ? 'active' : ''}" data-exam-answers="hide">试题卷</button>
          <button class="${answerMode ? 'active' : ''}" data-exam-answers="show">答案卷</button>
        </div>
        <button class="btn" data-print>打印 / 导出 PDF</button>
      </div>
      <div class="segmented exam-filters no-print">
        ${filterTypes.map(id => `
          <button class="${state.examType === id ? 'active' : ''}" data-qtype="${esc(id)}">
            ${id === 'all' ? `全部 ${QUESTIONS.length}` : `${typeName(id)} ${counts[id] || 0}`}
          </button>`).join('')}
      </div>
      <section class="exam-sheet">
        <header class="paper-header">
          <div class="paper-kicker">DESIGN HISTORY QUESTION BANK · COMPREHENSIVE PAPER</div>
          <h2>${esc(scopeName)}</h2>
          <p class="paper-subtitle">题库综合试卷 · 按题型与底本页码组织；非特定院校真题原卷，未标注分值与考试时间不做虚构。</p>
          <div class="paper-info-grid">
            <label>姓名<span></span></label>
            <label>学号<span></span></label>
            <label>报考单位<span></span></label>
            <label>日期<span></span></label>
          </div>
          <table class="paper-score-table">
            <thead>
              <tr><th>题号</th>${sections.map((s, i) => `<th>${CN_NUMBERS[i] || i + 1}</th>`).join('')}<th>总分</th></tr>
            </thead>
            <tbody>
              <tr><td>题量</td>${sections.map(s => `<td>${s.questions.length}</td>`).join('')}<td>${visibleQuestions.length}</td></tr>
              <tr><td>得分</td>${sections.map(() => '<td></td>').join('')}<td></td></tr>
            </tbody>
          </table>
          <div class="paper-notice">
            <strong>考生须知：</strong>请按题号顺序在答题纸或指定答题区域内作答；选择题填写对应选项，名词解释、简答与论述题应分点作答。本页为学习题库排版，不替代正式答题纸。
          </div>
        </header>
        ${sections.map(section => `
          <section class="paper-section">
            <h3>${CN_NUMBERS[section.index] || section.index + 1}、${esc(section.name)}
              <span>（共 ${section.questions.length} 题${section.id === 'choice' ? '，请将正确选项填入答题位置' : ''}）</span>
            </h3>
            ${section.questions.map((q, i) => paperQuestion(q, i + 1, answerMode)).join('')}
          </section>
        `).join('')}
        <footer class="paper-footer">史论与设计坐标总库 · 题库综合卷 · 整理自公开流传复习资料，版权归原作者所有</footer>
      </section>`;
  }

  const SUBJECT_NAMES = { china: '中国工艺美术史', theory: '设计概论', world: '世界现代设计史' };

  function qbSearchHaystack(q) {
    let h = QB_HAYSTACK.get(q.id);
    if (!h) {
      const a = q.answer || {};
      h = [
        q.question, q.answerText || '', a.summary || '', q.explanation || '',
        q.chapter || '', SUBJECT_NAMES[q.subject] || '', typeName(q.type),
        (q.examRefs || []).join(' '), (q.tags || []).join(' '), sourceLabel(q)
      ].join(' ').toLowerCase();
      QB_HAYSTACK.set(q.id, h);
    }
    return h;
  }

  function qbFilteredQuestions() {
    const tokens = state.examQuery.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const markFilter = state.examMarkFilter || 'all';
    let list = QUESTIONS.filter(q => {
      if (state.examType !== 'all' && q.type !== state.examType) return false;
      const unitFilter = state.examUnitFilter || 'all';
      if (unitFilter === '__unmapped__' && (q.unitIds || []).length) return false;
      if (unitFilter !== 'all' && unitFilter !== '__unmapped__' && !(q.unitIds || []).includes(unitFilter)) return false;
      const mark = progress.marks[q.id] || '';
      if (markFilter === 'wrong' && mark !== 'wrong') return false;
      if (markFilter === 'mastered' && mark !== 'mastered') return false;
      if (markFilter === 'unpracticed' && isAnswered(q)) return false;
      if (tokens.length) {
        const hay = qbSearchHaystack(q);
        for (const t of tokens) if (!hay.includes(t)) return false;
      }
      return true;
    });
    if (state.examSort === 'wrong-first') {
      const rank = q => (progress.marks[q.id] === 'wrong' ? 0 : isAnswered(q) ? 1 : 2);
      list = list.map((q, i) => ({ q, i, r: rank(q) }))
        .sort((a, b) => a.r - b.r || a.i - b.i).map(x => x.q);
    } else if (state.examSort === 'chapter') {
      list = list.map((q, i) => ({ q, i }))
        .sort((a, b) => String(a.q.chapter || '').localeCompare(String(b.q.chapter || ''), 'zh-CN') || a.i - b.i)
        .map(x => x.q);
    }
    return list;
  }

  function qbPageSlice(filtered) {
    const size = state.examPageSize || 40;
    const totalPages = Math.max(1, Math.ceil(filtered.length / size));
    if (state.examPage < 1) state.examPage = 1;
    if (state.examPage > totalPages) state.examPage = totalPages;
    const start = (state.examPage - 1) * size;
    return { pageItems: filtered.slice(start, start + size), totalPages, start };
  }

  function qbStatusInfo(q) {
    const mark = progress.marks[q.id] || '';
    if (mark === 'wrong') return { label: '错题', cls: 'wrong' };
    if (mark === 'mastered') return { label: '已掌握', cls: 'mastered' };
    const r = progress.responses[q.id];
    if (q.type === 'choice' && r && Number.isInteger(r.choice) && Number.isInteger(q.answerIndex)) {
      return r.choice === q.answerIndex ? { label: '答对', cls: 'ok' } : { label: '答错', cls: 'bad' };
    }
    if (isAnswered(q)) return { label: '已练', cls: 'done' };
    return { label: '未练', cls: 'idle' };
  }

  function qbSnippet(text, tokens) {
    const clean = String(text || '').replace(/\s+/g, ' ').trim();
    if (!tokens.length || clean.length <= 130) return clean;
    const lower = clean.toLowerCase();
    let pos = -1;
    for (const t of tokens) {
      const idx = lower.indexOf(t);
      if (idx !== -1 && (pos === -1 || idx < pos)) pos = idx;
    }
    if (pos === -1) return clean.slice(0, 128) + '…';
    const start = Math.max(0, pos - 28);
    const end = Math.min(clean.length, pos + 88);
    return (start > 0 ? '…' : '') + clean.slice(start, end) + (end < clean.length ? '…' : '');
  }

  function qbHighlight(text, tokens) {
    if (!tokens.length) return esc(text);
    const lower = text.toLowerCase();
    const ranges = [];
    for (const t of tokens) {
      if (!t) continue;
      let from = 0;
      while (from < lower.length) {
        const idx = lower.indexOf(t, from);
        if (idx === -1) break;
        ranges.push([idx, idx + t.length]);
        from = idx + t.length;
      }
    }
    if (!ranges.length) return esc(text);
    ranges.sort((a, b) => a[0] - b[0] || b[1] - a[1]);
    const merged = [];
    for (const r of ranges) {
      const last = merged[merged.length - 1];
      if (last && r[0] <= last[1]) last[1] = Math.max(last[1], r[1]);
      else merged.push(r.slice());
    }
    let out = '';
    let cursor = 0;
    for (const [s, e] of merged) {
      out += esc(text.slice(cursor, s)) + '<mark>' + esc(text.slice(s, e)) + '</mark>';
      cursor = e;
    }
    return out + esc(text.slice(cursor));
  }

  function qbSearchClearBtnHtml() {
    return state.examQuery
      ? '<button type="button" class="qb-search-clear" data-qb-clear-search aria-label="清空搜索" title="清空搜索">×</button>'
      : '<kbd class="qb-kbd" aria-hidden="true">/</kbd>';
  }

  function qbBannerHtml() {
    const n = state.examNotice;
    if (!n) return '';
    return `
      <div class="f-banner ${n.kind === 'warn' ? 'warn' : 'ok'}" role="status">
        <span class="f-banner-icon" aria-hidden="true">${n.kind === 'warn' ? '!' : '✓'}</span>
        <span class="f-banner-text">${esc(n.text)}</span>
        <button type="button" class="f-banner-close" data-notice-close aria-label="关闭提示">×</button>
      </div>`;
  }

  function qbBatchBarHtml() {
    const count = Object.keys(state.examSelected || {}).length;
    if (!count) return '';
    return `
      <div class="qb-batch-bar" role="region" aria-label="批量操作">
        <div class="qb-batch-info">
          <input type="checkbox" class="qb-batch-cb" checked tabindex="-1" aria-hidden="true" disabled>
          <span>已选择 <strong>${count}</strong> 项</span>
        </div>
        <div class="qb-batch-actions">
          <button type="button" data-qb-batch="wrong">标为错题</button>
          <button type="button" data-qb-batch="mastered">标为已掌握</button>
          <button type="button" data-qb-batch="clear">清除标记</button>
          <span class="qb-batch-sep" aria-hidden="true"></span>
          <button type="button" data-qb-deselect>取消</button>
        </div>
      </div>`;
  }

  function qbPageNumbersHtml(current, total) {
    if (total <= 7) {
      return Array.from({ length: total }, (_, i) => i + 1)
        .map(p => `<button type="button" class="qb-page-num ${p === current ? 'active' : ''}" data-qb-page="${p}" aria-current="${p === current ? 'page' : 'false'}">${p}</button>`)
        .join('');
    }
    const set = new Set([1, total, current - 1, current, current + 1]);
    if (current <= 3) [2, 3, 4].forEach(p => set.add(p));
    if (current >= total - 2) [total - 3, total - 2, total - 1].forEach(p => set.add(p));
    const pages = [...set].filter(p => p >= 1 && p <= total).sort((a, b) => a - b);
    let html = '';
    let prev = 0;
    for (const p of pages) {
      if (prev && p - prev > 1) html += '<span class="qb-ellipsis">…</span>';
      html += `<button type="button" class="qb-page-num ${p === current ? 'active' : ''}" data-qb-page="${p}" aria-current="${p === current ? 'page' : 'false'}">${p}</button>`;
      prev = p;
    }
    return html;
  }

  function qbDetailRowHtml(q) {
    const a = q.answer || {};
    const freeAnswer = String(q.answerText || a.summary || '');
    const redundantKeyOnly = q.type === 'choice' && (/^[A-D][．.。、]?$/i.test(freeAnswer.trim()) || freeAnswer.trim() === String(q.explanation || '').trim());
    const showFreeAnswer = Boolean(freeAnswer.trim()) && !redundantKeyOnly;
    const choiceAnswer = q.type === 'choice' && Number.isInteger(q.answerIndex)
      ? `${'ABCDEFGH'[q.answerIndex] || ''}. ${q.options[q.answerIndex] || ''}` : '';
    const mark = progress.marks[q.id] || '';
    const meta = [
      typeName(q.type),
      SUBJECT_NAMES[q.subject] || '',
      q.chapter || '',
      q.periodId ? periodName(q.periodId) : '',
      ...(q.examRefs || []).slice(0, 2)
    ].filter(Boolean);
    return `
      <tr class="qb-detail-row">
        <td colspan="4">
          <div class="qb-detail-inner">
            <div class="qb-detail-meta">
              ${meta.map(m => `<span class="qb-meta-chip">${esc(m)}</span>`).join('')}
              ${(q.unitIds || []).map(uid => {
                const u = UNIT_INDEX_MAP.get(uid);
                return u ? `<button type="button" class="qb-unit-chip" data-goto-unit="${esc(uid)}" title="跳转至设计史框架对应单元（按底本完整章名人工核定，原 chapter 未改）">${esc(u.shortTitle)}</button>` : '';
              }).join('')}
              ${sourceLabel(q) ? `<span class="qb-detail-source">${esc(sourceLabel(q))}</span>` : ''}
              <span class="qb-detail-precision" title="页码定位到 PDF 物理起始页，非题级唯一锚点">溯源到页</span>
            </div>
            <div class="qb-detail-stem">${questionHtml(q)}</div>
            ${q.options?.length ? `<ul class="qb-detail-options">${q.options.map((o, i) => `<li class="${q.type === 'choice' && q.answerIndex === i ? 'is-right' : ''}"><strong>${'ABCD'[i] || i + 1}.</strong> ${esc(o)}</li>`).join('')}</ul>` : ''}
            <div class="answer qb-detail-answer">
              <h4>参考答案与解析</h4>
              ${choiceAnswer ? `<div class="qb-choice-ans"><strong>正确答案：</strong>${esc(choiceAnswer)}</div>` : ''}
              ${showFreeAnswer ? `<div class="ans-rich">${formatAnswerHtml(freeAnswer)}</div>` : ''}
              ${a.points ? `<h4>得分点</h4><ul>${a.points.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}
              ${q.explanation ? `<div class="qb-exp-block ans-rich">${formatAnswerHtml(q.explanation)}</div>` : ''}
            </div>
            <div class="qb-detail-actions">
              <button type="button" class="btn" data-qb-mark-one="wrong" data-qid="${esc(q.id)}">${mark === 'wrong' ? '取消错题标记' : '标为错题'}</button>
              <button type="button" class="btn" data-qb-mark-one="mastered" data-qid="${esc(q.id)}">${mark === 'mastered' ? '取消已掌握标记' : '标为已掌握'}</button>
            </div>
          </div>
        </td>
      </tr>`;
  }

  function qbResultsHtml(filterTypes, counts) {
    const filtered = qbFilteredQuestions();
    const { pageItems, totalPages, start } = qbPageSlice(filtered);
    const end = Math.min(filtered.length, start + pageItems.length);
    const tokens = state.examQuery.trim().toLowerCase().split(/\s+/).filter(Boolean);
    return `
      <div class="qb-summary-bar">
        <div class="qb-summary-left">
          <strong>共 ${filtered.length} 题</strong>
          ${filtered.length !== QUESTIONS.length ? `<span class="qb-filtered-hint">（已从 ${QUESTIONS.length} 题中筛选）</span>` : ''}
          ${state.examQuery ? `<span class="qb-query-chip">关键词：${esc(state.examQuery)}</span>` : ''}
          ${state.examUnitFilter && state.examUnitFilter !== 'all' ? `<span class="qb-query-chip">${esc(state.examUnitFilter === '__unmapped__' ? '框架单元：未硬绑（留空）' : `框架单元：${UNIT_INDEX_MAP.get(state.examUnitFilter)?.shortTitle || state.examUnitFilter}`)}</span>` : ''}
        </div>
        <div class="qb-summary-right">
          ${pageItems.length ? `<button type="button" class="qb-page-nav qb-bulk-toggle-btn no-print" data-qb-expand-page="1" ${pageItems.every(q => state.examExpanded[q.id]) ? 'disabled' : ''}>展开本页</button>
          <button type="button" class="qb-page-nav qb-bulk-toggle-btn no-print" data-qb-collapse-all="1" ${Object.keys(state.examExpanded).length ? '' : 'disabled'}>全部收起</button>` : ''}
          <label class="qb-pagesize-label">每页
            <select class="qb-pagesize" data-qb-page-size aria-label="每页题数">
              ${[20, 40, 80].map(s => `<option value="${s}" ${state.examPageSize === s ? 'selected' : ''}>${s}</option>`).join('')}
            </select>
          </label>
          ${pageItems.length ? `<span class="qb-range-text">第 ${start + 1}–${end} 题 · 第 ${state.examPage}/${totalPages} 页</span>` : ''}
        </div>
      </div>
      ${pageItems.length ? `
        <div class="qb-table-wrap">
          <table class="qb-table">
            <thead>
              <tr>
                <th class="qb-col-check"><input type="checkbox" id="qbCheckAll" data-qb-check-all aria-label="全选本页题目"></th>
                <th class="qb-col-stem">题目（点击展开答案与标记）</th>
                <th class="qb-col-status">状态</th>
                <th class="qb-col-act"><span class="qb-sr-only">展开</span></th>
              </tr>
            </thead>
            <tbody>
              ${pageItems.map(q => {
                const id = q.id;
                const selected = Boolean(state.examSelected[id]);
                const expanded = Boolean(state.examExpanded[id]);
                const st = qbStatusInfo(q);
                const sub = [SUBJECT_NAMES[q.subject], q.chapter || typeName(q.type)].filter(Boolean).join(' · ');
                return `
                  <tr class="qb-row ${selected ? 'is-selected' : ''} ${expanded ? 'is-expanded' : ''}" data-qrow="${esc(id)}">
                    <td class="qb-col-check"><input type="checkbox" data-qb-check="${esc(id)}" ${selected ? 'checked' : ''} aria-label="选择此题"></td>
                    <td class="qb-col-stem">
                      <button type="button" class="qb-stem-btn" data-qb-expand="${esc(id)}" aria-expanded="${expanded}">
                        <span class="qb-type-tag t-${esc(q.type)}">${esc(typeName(q.type))}</span>
                        <span class="qb-stem-text">${qbHighlight(qbSnippet(q.question, tokens), tokens)}</span>
                      </button>
                      <div class="qb-row-sub">${esc(sub)}</div>
                    </td>
                    <td class="qb-col-status"><span class="qb-status s-${st.cls}"><i></i>${st.label}</span></td>
                    <td class="qb-col-act">
                      <button type="button" class="qb-expand-btn" data-qb-expand="${esc(id)}" aria-expanded="${expanded}" aria-label="${expanded ? '收起' : '展开'}题目详情">
                        <span class="qb-act-text">${expanded ? '收起' : '展开'}</span><span class="qb-chevron" aria-hidden="true">›</span>
                      </button>
                    </td>
                  </tr>
                  ${expanded ? qbDetailRowHtml(q) : ''}`;
              }).join('')}
            </tbody>
          </table>
        </div>
        <div class="qb-pagination no-print" aria-label="分页">
          <button type="button" class="qb-page-nav" data-qb-page="prev" ${state.examPage <= 1 ? 'disabled' : ''}>上一页</button>
          <div class="qb-page-nums">${qbPageNumbersHtml(state.examPage, totalPages)}</div>
          <span class="qb-page-mobile-info">${state.examPage} / ${totalPages}</span>
          <button type="button" class="qb-page-nav" data-qb-page="next" ${state.examPage >= totalPages ? 'disabled' : ''}>下一页</button>
        </div>` : `
        <div class="qb-empty">
          <p>没有符合条件的题目。</p>
          <button type="button" class="btn" data-qb-reset-filters>清空搜索与筛选条件</button>
        </div>`}`;
  }

  function unitFilterSelectHtml() {
    const unitCounts = new Map();
    UNIT_LIST.forEach(u => unitCounts.set(u.id, 0));
    QUESTIONS.forEach(q => (q.unitIds || []).forEach(uid => {
      if (unitCounts.has(uid)) unitCounts.set(uid, unitCounts.get(uid) + 1);
    }));
    const unmappedCount = QUESTIONS.filter(q => !(q.unitIds || []).length).length;
    const uf = state.examUnitFilter || 'all';
    const groupHtml = (subId, label) => `
      <optgroup label="${esc(label)}">
        ${UNIT_LIST.filter(u => u.subject === subId).map(u => `<option value="${esc(u.id)}" ${uf === u.id ? 'selected' : ''}>${esc(u.shortTitle)}（${unitCounts.get(u.id)} 题）</option>`).join('')}
      </optgroup>`;
    return `
      <label class="qb-field qb-unit-field">
        <span class="qb-field-label">框架单元</span>
        <select class="qb-select" data-qb-unit-filter aria-label="按框架单元筛选">
          <option value="all" ${uf === 'all' ? 'selected' : ''}>全部框架单元（${QUESTIONS.length}）</option>
          ${groupHtml('china', '中国工艺美术史 · 11 单元')}
          ${groupHtml('world', '世界现代设计史 · 11 单元')}
          <option value="__unmapped__" ${uf === '__unmapped__' ? 'selected' : ''}>未硬绑单元（总论/跨期/无原章 ${unmappedCount} 题）</option>
        </select>
      </label>`;
  }

  function qbTracePanelHtml() {
    const total = QUESTIONS.length || 1;
    const withDoc = QUESTIONS.filter(q => q.sourceDocId).length;
    const withPage = QUESTIONS.filter(q => q.sourceDocId && q.sourcePage).length;
    const pageGroups = new Map();
    QUESTIONS.forEach(q => {
      if (!q.sourceDocId || !q.sourcePage) return;
      const key = `${q.sourceDocId}#${q.sourcePage}`;
      pageGroups.set(key, (pageGroups.get(key) || 0) + 1);
    });
    const sharedPageQuestions = QUESTIONS.filter(q => q.sourceDocId && q.sourcePage && pageGroups.get(`${q.sourceDocId}#${q.sourcePage}`) > 1).length;
    const soloPageQuestions = (QUESTIONS.length - sharedPageQuestions);
    const pct = n => (n / total * 100).toFixed(1);
    const proofCount = QUESTIONS.filter(q => q.reviewStatus === 'needs_proofread').length;
    const rebuiltCount = QUESTIONS.filter(q => q.reviewStatus === 'source_rebuilt').length;
    const mappedCount = QUESTIONS.filter(q => (q.unitIds || []).length).length;
    const multiUnitCount = QUESTIONS.filter(q => (q.unitIds || []).length > 1).length;
    const emptyChapterCount = QUESTIONS.filter(q => !String(q.chapter || '').trim()).length;
    const unmappedCount = QUESTIONS.length - mappedCount;
    return `
      <details class="card qb-trace-card" id="qbTraceCard" open>
        <summary>溯源精度与校对进度（两套独立口径）：底本可回溯 ${withDoc} ｜ 题级到页溯源 ${withPage} ｜ 题级锚点 0 ｜ 解析待校对 ${proofCount}</summary>
        <div class="qb-trace-body">
          <div class="qb-trace-grid">
            <div class="qb-trace-cell">
              <span class="qb-trace-kicker">第 1 级 · 底本可回溯</span>
              <strong>${withDoc} / ${total} 题</strong>
              <p>全部题都登记了底本 docId 与来源简称，能回到具体复习资料底本。</p>
            </div>
            <div class="qb-trace-cell">
              <span class="qb-trace-kicker">第 2 级 · 页码可定位（题级到页溯源）</span>
              <strong>${withPage} / ${total} 题</strong>
              <p>有 PDF 物理页码（如 PDF p.6 / OCR p0006）。实测 ${withPage} 题仅落在 <b>${pageGroups.size}</b> 个起始页上：<b>${sharedPageQuestions} 题（${pct(sharedPageQuestions)}%）所在起始页另有他题</b>，仅 ${total - sharedPageQuestions} 题独占起始页——因此只能定位到「页」，不能唯一定位到「题」。详情页统一标注「溯源到页」。</p>
            </div>
            <div class="qb-trace-cell">
              <span class="qb-trace-kicker">第 3 级 · 题级锚点（暂缺）</span>
              <strong>0 题</strong>
              <p>页内尚无经核验的题号/段落锚点（OCR 底本题号常有漏排或重排），不宣称「逐题唯一定位」。后续若补锚点需与校对进度一起验收。</p>
            </div>
          </div>
          <div class="qb-proof-row">
            <div><strong>校对进度（独立口径，不等于溯源层级）：</strong>解析待校对 <b>${proofCount}</b> 题（${pct(proofCount)}%） · 其余已重建/清洗题 <b>${rebuiltCount}</b> 题（${pct(rebuiltCount)}%）。来源定位只表示「去哪一页核对」，不代表该题文字已经校对完成。</div>
            <div><strong>框架单元归组（独立 unitIds）：</strong>已归单元 <b>${mappedCount}</b> 题（含跨双单元 ${multiUnitCount} 题） · 留空 <b>${unmappedCount}</b> 题（其中底本无原章 ${emptyChapterCount} 题，其余 ${unmappedCount - emptyChapterCount} 题为总论或跨期国别章，经人工核定不强绑）。</div>
          </div>
        </div>
      </details>`;
  }

  function compactListExamView(counts, filterTypes) {
    const wrongCount = Object.values(progress.marks).filter(v => v === 'wrong').length;
    const masteredCount = Object.values(progress.marks).filter(v => v === 'mastered').length;
    const unpracticedCount = QUESTIONS.filter(q => !isAnswered(q)).length;
    return `
      <div class="page-head">
        <h1>题库自测</h1>
        <p>共 ${QUESTIONS.length} 题 · 紧凑列表支持全文搜索、勾选批量标记与随机抽题练习，错题与练习进度保存在本机浏览器。</p>
      </div>
      <div class="exam-toolbar f-toolbar no-print">
        <div class="f-tb-group">
          ${examModeSwitch()}
          <span class="f-tb-sep" aria-hidden="true"></span>
          <button type="button" class="btn primary" data-qb-random>随机抽 20 题练习</button>
        </div>
        <div class="f-tb-group f-tb-right">
          ${examResourceButtons()}
          <span class="f-tb-sep" aria-hidden="true"></span>
          <button type="button" class="btn" data-progress-export>导出进度</button>
          <button type="button" class="btn" data-progress-import>导入进度</button>
          <input type="file" id="progressImportFile" accept=".json,application/json" hidden>
        </div>
      </div>
      <div id="qbNoticeSlot">${qbBannerHtml()}</div>
      ${qbTracePanelHtml()}
      <section class="qb-panel no-print" aria-label="题库紧凑列表">
        <div class="qb-controls">
          <div class="qb-search-row">
            <div class="qb-search" role="search">
              <svg class="qb-search-icon" viewBox="0 0 20 20" fill="none" aria-hidden="true">
                <circle cx="8.5" cy="8.5" r="5.5" stroke="currentColor" stroke-width="1.7"/>
                <path d="M12.7 12.7L17 17" stroke="currentColor" stroke-width="1.7" stroke-linecap="square"/>
              </svg>
              <input type="text" id="qbSearchInput" placeholder="搜索题干、答案、章节或院校来源" title="支持多关键词空格分隔（AND 关系），如：包豪斯 1925；按 / 快捷聚焦，Esc 清空" value="${esc(state.examQuery)}" autocomplete="off" aria-label="题库全文搜索">
              <span id="qbSearchClearSlot">${qbSearchClearBtnHtml()}</span>
            </div>
            <label class="qb-field">
              <span class="qb-field-label">状态</span>
              <select class="qb-select" data-qb-mark-filter>
                <option value="all" ${state.examMarkFilter === 'all' ? 'selected' : ''}>全部状态</option>
                <option value="wrong" ${state.examMarkFilter === 'wrong' ? 'selected' : ''}>错题标记 (${wrongCount})</option>
                <option value="mastered" ${state.examMarkFilter === 'mastered' ? 'selected' : ''}>已掌握 (${masteredCount})</option>
                <option value="unpracticed" ${state.examMarkFilter === 'unpracticed' ? 'selected' : ''}>未练习 (${unpracticedCount})</option>
              </select>
            </label>
            ${unitFilterSelectHtml()}
            <label class="qb-field">
              <span class="qb-field-label">排序</span>
              <select class="qb-select" data-qb-sort>
                <option value="default" ${state.examSort === 'default' ? 'selected' : ''}>默认题序</option>
                <option value="wrong-first" ${state.examSort === 'wrong-first' ? 'selected' : ''}>错题优先</option>
                <option value="chapter" ${state.examSort === 'chapter' ? 'selected' : ''}>按章节</option>
              </select>
            </label>
          </div>
          <div class="segmented qb-types" aria-label="题型筛选">
            ${filterTypes.map(id => `
              <button type="button" class="${state.examType === id ? 'active' : ''}" data-qtype="${esc(id)}">
                ${id === 'all' ? `全部 ${QUESTIONS.length}` : `${typeName(id)} ${counts[id] || 0}`}
              </button>`).join('')}
          </div>
        </div>
        <div id="qbBatchBarHost">${qbBatchBarHtml()}</div>
        <div id="qbResultsHost">${qbResultsHtml(filterTypes, counts)}</div>
      </section>`;
  }

  function compactFilterContext() {
    const counts = QUESTIONS.reduce((acc, q) => {
      acc[q.type] = (acc[q.type] || 0) + 1;
      return acc;
    }, {});
    const filterTypes = ['all', ...D.framework.questionTypes.map(x => x.id).filter(id => counts[id])];
    Object.keys(counts).forEach(id => {
      if (!filterTypes.includes(id)) filterTypes.push(id);
    });
    return { counts, filterTypes };
  }

  function refreshCompactResults() {
    const host = document.getElementById('qbResultsHost');
    if (!host) return;
    const { counts, filterTypes } = compactFilterContext();
    host.innerHTML = qbResultsHtml(filterTypes, counts);
    syncQbMasterCheckbox();
    const batchHost = document.getElementById('qbBatchBarHost');
    if (batchHost) batchHost.innerHTML = qbBatchBarHtml();
    const clearSlot = document.getElementById('qbSearchClearSlot');
    if (clearSlot) clearSlot.innerHTML = qbSearchClearBtnHtml();
  }

  function syncQbMasterCheckbox() {
    const master = document.getElementById('qbCheckAll');
    if (!master) return;
    const boxes = [...document.querySelectorAll('[data-qb-check]')];
    const checkedCount = boxes.filter(b => b.checked).length;
    master.checked = boxes.length > 0 && checkedCount === boxes.length;
    master.indeterminate = checkedCount > 0 && checkedCount < boxes.length;
  }

  function setQbNotice(text, kind = 'ok') {
    state.examNotice = { text, kind };
    const slot = document.getElementById('qbNoticeSlot');
    if (slot) slot.innerHTML = qbBannerHtml();
  }

  function applyMarks(ids, action) {
    ids.forEach(id => {
      if (!QUESTION_BY_ID.has(id)) return;
      if (action === 'clear') delete progress.marks[id];
      else if (progress.marks[id] === action) delete progress.marks[id];
      else progress.marks[id] = action;
    });
    saveProgress();
  }

  function runRandomQuiz() {
    const pool = qbFilteredQuestions();
    if (!pool.length) {
      setQbNotice('当前筛选条件下没有可抽取的题目，请先清空搜索或调整题型筛选。', 'warn');
      return;
    }
    const shuffled = pool.slice();
    for (let i = shuffled.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
    }
    state.examRandomIds = shuffled.slice(0, 20).map(q => q.id);
    state.examType = 'all';
    state.examMode = 'practice';
    state.examNotice = null;
    render();
  }

  function exportProgressFile() {
    const payload = {
      app: 'design-history-atlas',
      format: 1,
      exportedAt: new Date().toISOString(),
      responses: progress.responses,
      marks: progress.marks
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    const day = new Date().toISOString().slice(0, 10).replace(/-/g, '');
    a.href = url;
    a.download = `design-atlas-progress-${day}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
    setQbNotice('已导出学习进度与标记 JSON 备份文件。', 'ok');
  }

  async function importProgressFile(file) {
    if (!file) return;
    try {
      const parsed = JSON.parse(await file.text());
      if (!parsed || typeof parsed !== 'object' || !parsed.responses || typeof parsed.responses !== 'object' || Array.isArray(parsed.responses)) {
        throw new Error('invalid shape');
      }
      let restored = 0;
      Object.entries(parsed.responses).forEach(([id, r]) => {
        if (QUESTION_BY_ID.has(id) && r && typeof r === 'object') {
          progress.responses[id] = r;
          restored += 1;
        }
      });
      if (parsed.marks && typeof parsed.marks === 'object' && !Array.isArray(parsed.marks)) {
        Object.entries(parsed.marks).forEach(([id, m]) => {
          if (!QUESTION_BY_ID.has(id)) return;
          if (m === 'wrong' || m === 'mastered') progress.marks[id] = m;
          else if (!m) delete progress.marks[id];
        });
      }
      saveProgress();
      render();
      setQbNotice(`已合并导入进度备份，恢复 ${restored} 道题的作答/练习记录（其余本地题目记录保留）。`, 'ok');
    } catch (err) {
      setQbNotice('导入失败：所选文件不是有效的学习进度 JSON 备份。', 'warn');
    }
  }

  function examView() {
    if (state.examTab === 'maps' || state.examTab === 'priority') {
      const isMaps = state.examTab === 'maps';
      return `
        <div class="page-head">
          <h1>${isMaps ? '资料导图' : '章节题量优先级'}</h1>
          <p>外部复习资料的结构化导图与题库章节分布 · 供核对来源索引与安排复习优先级。</p>
        </div>
        <div class="exam-toolbar no-print">
          <div class="segmented">
            <button type="button" data-exam-tab="quiz">返回题库练习</button>
            <button type="button" class="${isMaps ? 'active' : ''}" data-exam-tab="maps">资料导图</button>
            <button type="button" class="${!isMaps ? 'active' : ''}" data-exam-tab="priority">章节题量</button>
          </div>
        </div>
        ${isMaps ? externalMindmapView() : (mindmapPriorityView() || '<section class="card"><p>暂无带章节标签的题目可供统计。</p></section>')}`;
    }
    const counts = QUESTIONS.reduce((acc, q) => {
      acc[q.type] = (acc[q.type] || 0) + 1;
      return acc;
    }, {});
    const filterTypes = ['all', ...D.framework.questionTypes.map(x => x.id).filter(id => counts[id])];
    Object.keys(counts).forEach(id => {
      if (!filterTypes.includes(id)) filterTypes.push(id);
    });
    const visibleQuestions = state.examType === 'all'
      ? QUESTIONS
      : QUESTIONS.filter(q => q.type === state.examType);

    if (state.examMode === 'list') return compactListExamView(counts, filterTypes);
    if (state.examMode === 'practice') return practiceExamView();
    return paperExamView(visibleQuestions, counts, filterTypes);
  }

  function examSourceGroups() {
    const groups = new Map();
    QUESTIONS.forEach(q => {
      sourceRefsOf(q).forEach(r => {
        const key = r.docId || r.title || r.shortTitle;
        if (!key) return;
        if (!groups.has(key)) {
          groups.set(key, {
            ...r,
            count: 0,
            pages: new Set()
          });
        }
        const group = groups.get(key);
        group.count += 1;
        if (Number.isInteger(r.page)) group.pages.add(r.page);
      });
    });

    return [...groups.values()].map(g => {
      const catalogDoc = SOURCE_CATALOG.documents.find(x => x.shaPrefix === g.docId);
      const pages = [...g.pages].sort((a, b) => a - b);
      const pageRange = pages.length
        ? (pages.length <= 8 ? pages.join('、') : `${pages[0]}–${pages[pages.length - 1]}（题目起始页覆盖 ${pages.length} 页）`)
        : '';
      return {
        ...g,
        pageRange,
        note: catalogDoc?.bibliographicNote || '',
        urls: catalogDoc?.referenceUrls || []
      };
    });
  }

  function frameworkUnitItem(unit) {
    if (typeof unit !== 'string') {
      return {
        title: unit.title || '',
        detail: unit.detail || '',
        children: unit.children || []
      };
    }
    const [title, ...rest] = unit.split(/[：:]/);
    return { title, detail: rest.join('：') };
  }

  function theoryMindTree(module) {
    const works = D.academicSources?.works || [];
    return {
      root: module.name,
      summary: module.summary,
      sections: [{
        title: '理论专题',
        groups: (module.groups || []).map(group => ({
          title: group.title,
          detail: group.sourceNote || '',
          sourceRefs: (group.sourceIds || [])
            .map(id => works.find(work => work.id === id))
            .filter(Boolean)
            .map(work => work.title),
          items: group.nodes || []
        }))
      }]
    };
  }

  function theoryView(kind) {
    const module = THEORY_MODULES[kind] || THEORY_MODULES.design;
    const lensItems = (module.groups || []).flatMap(g =>
      (g.nodes || []).flatMap(n => (n.lensNotes || []).map(item => ({ ...item })))
    );
    return `
      <div class="page-head">
        <h1>${esc(module.name)}</h1>
        <p>${esc(module.summary)}</p>
      </div>
      ${renderMindTree(theoryMindTree(module), { compact: true })}
      ${renderLensCards(lensItems, { title: '宏观解释视角（解释层 · 非考点结论，独立区块呈现）' })}`;
  }

  function designTheoryView() {
    return theoryView('design');
  }

  function artTheoryView() {
    return theoryView('art');
  }

  function renderMindTree(tree, options = {}) {
    if (!tree) return '';
    const sections = tree.sections || [{ groups: tree.groups || [] }];
    return `
      <div class="mind-canvas${options.compact ? ' compact' : ''}">
        ${options.compact ? '' : `<div class="mind-root">${esc(tree.root || '知识导图')}</div>`}
        ${!options.compact && tree.summary ? `<p class="mind-summary">${esc(tree.summary)}</p>` : ''}
        ${sections.map(section => `
          <section class="mind-section">
            ${section.title ? `<h2 class="mind-section-title">${esc(section.title)}</h2>` : ''}
            <div class="mind-branch-grid">
              ${(section.groups || []).map(group => `
                <article class="mind-branch ${group.tone ? `tone-${esc(group.tone)}` : ''}">
                  <header class="mind-branch-head">
                    <h3>${esc(group.title)}</h3>
                    ${group.tag ? `<span>${esc(group.tag)}</span>` : ''}
                  </header>
                  ${group.detail ? `<p class="mind-branch-detail">${esc(group.detail)}</p>` : ''}
                  ${group.sourceRefs?.length ? `
                    <div class="mind-source-refs">
                      <span>文献依据</span>
                      ${group.sourceRefs.map(title => `<em>${esc(title)}</em>`).join('')}
                    </div>` : ''}
                  ${group.items?.length ? `
                    <ul class="mind-nodes">
                      ${group.items.map(item => {
                        const node = typeof item === 'string' ? { title: item } : item;
                        return `
                          <li>
                            <strong>${esc(node.title || '')}</strong>
                            ${node.detail ? `<p>${esc(node.detail)}</p>` : ''}
                            ${node.children?.length ? `
                              <ul class="mind-subnodes">
                                ${node.children.map(child => {
                                  const sub = typeof child === 'string' ? { title: child } : child;
                                  return `<li><span>${esc(sub.title || '')}</span>${sub.detail ? `<em>${esc(sub.detail)}</em>` : ''}</li>`;
                                }).join('')}
                              </ul>` : ''}
                          </li>`;
                      }).join('')}
                    </ul>` : ''}
                </article>`).join('')}
            </div>
          </section>`).join('')}
      </div>`;
  }

  function designMovementsView() {
    const data = MOVEMENT_TIMELINE || {};
    const movements = data.movements || [];
    if (!movements.length) {
      return `
        <section class="card"><h2>运动年表</h2><p>尚未配置结构化运动年表数据。</p></section>
        <div class="notice">请先运行 tools/export_bank_data.py 导出运动年表数据后重新构建。</div>`;
    }

    const domain = data.domain || { startYear: 1820, endYear: 2025 };
    const startYear = domain.startYear;
    const endYear = domain.endYear;
    const span = endYear - startYear;
    const phaseMap = Object.fromEntries((data.phases || []).map(x => [x.id, x]));
    const chapterMap = Object.fromEntries((data.chapters || []).map(x => [x.id, x.label]));
    const chapterOptions = (data.chapters || []).filter(x =>
      x.id === 'all' || movements.some(m => m.chapter === x.id)
    );
    const regionFilters = [
      ['all', '全部地区'], ['英', '英国'], ['德', '德奥'], ['美', '美国'],
      ['瑞士', '瑞士'], ['意', '意大利'], ['日', '日本'], ['国际', '国际']
    ];

    const chapterId = chapterOptions.some(x => x.id === state.timelineChapter)
      ? state.timelineChapter
      : 'all';
    const regionId = regionFilters.some(x => x[0] === state.timelineRegion)
      ? state.timelineRegion
      : 'all';

    const filtered = movements.filter(m => {
      const chapterMatch = chapterId === 'all' || m.chapter === chapterId;
      const regionMatch = regionId === 'all' || String(m.region || '').includes(regionId);
      return chapterMatch && regionMatch;
    });
    const selected = filtered.find(m => m.id === state.timelineSelected)
      || filtered[0]
      || movements.find(m => m.id === state.timelineSelected)
      || movements[0];

    const position = year => Math.max(0, Math.min(100, ((year - startYear) / span) * 100));
    const ticks = [];
    for (let year = Math.ceil(startYear / 20) * 20; year <= Math.min(endYear, 2025); year += 20) {
      ticks.push(year);
    }

    const detailList = (title, items) => items?.length ? `
      <section class="tl-list">
        <h3>${esc(title)}</h3>
        <ul>${items.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
      </section>` : '';
    const linkedStyleId = selected ? styleIdForMovement(selected) : '';
    const linkedStyleItem = linkedStyleId ? (D.framework.styleAxis?.items || []).find(s => s.id === linkedStyleId) : null;

    return `
      <section class="card art-scale-intro">
        <h2>${esc(data.title || '世界现代设计运动年表')}</h2>
        <p>${esc(data.summary || '')}</p>
      </section>

      <section class="card tl-filters no-print">
        <div class="segmented">
          ${chapterOptions.map(x => `
            <button type="button" class="${x.id === chapterId ? 'active' : ''}" data-timeline-chapter="${esc(x.id)}">
              ${esc(x.label)}
            </button>`).join('')}
        </div>
        <div class="tl-chip-row">
          ${regionFilters.map(([id, label]) => `
            <button type="button" class="tl-chip ${id === regionId ? 'active' : ''}" data-timeline-region="${esc(id)}">
              ${esc(label)}
            </button>`).join('')}
        </div>
      </section>

      <section class="tl-chart">
        <div class="tl-inner">
          <div class="tl-grid tl-axis" aria-hidden="true">
            <span></span>
            <div class="tl-track">
              ${ticks.map(year => `<span class="tl-tick" style="left:${position(year)}%">${year}</span>`).join('')}
            </div>
            <span></span>
          </div>
          <div class="tl-grid tl-head">
            <span>运动 / 流派</span>
            <span>时间轴</span>
            <span>地区 / 年代</span>
          </div>
          ${filtered.length ? filtered.map(m => {
            const color = phaseMap[m.phaseId]?.color || 'var(--accent)';
            const barEnd = m.endYear ?? (m.ongoing ? endYear : (m.startYear + 8));
            const left = position(m.startYear);
            const width = Math.max(1.4, position(barEnd) - left);
            return `
              <button type="button" class="tl-grid tl-row ${selected?.id === m.id ? 'active' : ''}" data-timeline-id="${esc(m.id)}">
                <span class="tl-name">
                  <i class="tl-dot" style="background:${esc(color)}"></i>
                  ${esc(m.name)}
                </span>
                <span class="tl-track">
                  <span class="tl-bar" style="left:${left}%;width:${width}%;background:${esc(color)}"></span>
                </span>
                <span class="tl-meta">
                  <em>${esc(m.region || '—')}</em>
                  <span>${esc(m.yearLabel)}</span>
                </span>
              </button>`;
          }).join('') : '<div class="notice tl-empty">当前筛选条件下没有运动条目。</div>'}
        </div>
      </section>

      ${selected ? `
        <article class="card tl-detail">
          <header class="tl-detail-head">
            <div>
              <span class="source-kind">${esc(chapterMap[selected.chapter] || '设计史专题')}</span>
              <h2>${esc(selected.fullTitle || selected.name)}</h2>
            </div>
            <div class="pill-row">
              ${selected.region ? `<span class="pill exam">${esc(selected.region)}</span>` : ''}
              ${selected.yearLabel ? `<span class="pill">${esc(selected.yearLabel)}</span>` : ''}
              ${phaseMap[selected.phaseId] ? `<span class="pill">${esc(phaseMap[selected.phaseId].label)}</span>` : ''}
            </div>
          </header>
          ${linkedStyleItem ? `
            <div class="actions no-print tl-detail-links">
              <button type="button" class="btn" data-movement-jump-style="${esc(linkedStyleItem.id)}" data-style-slug-kind="${selected.id === linkedStyleItem.id ? 'same' : 'alias'}">去风格主轴对照：${esc(linkedStyleItem.shortName)}</button>
              <span class="tl-link-note">${selected.id === linkedStyleItem.id ? `同 slug 互认（${esc(selected.id)}）` : `slug 别名对应（${esc(selected.id)} ↔ ${esc(linkedStyleItem.id)}）`} · 主键未改，仅做交叉跳转</span>
            </div>` : ''}
          <div class="grid cols-3">
            ${detailList('代表人物', selected.people)}
            ${detailList('代表作品 / 事件', selected.works)}
            ${detailList('评价与影响', selected.evaluation)}
          </div>
          ${selected.note ? `
            <div class="answer tl-note">
              <h4>学习笔记</h4>
              <div>${longText(selected.note)}</div>
            </div>` : ''}
        </article>` : ''}
    `;
  }

  function artTimelineScaleView() {
    const data = ART_TIMELINE || {};
    const movements = [...(data.movements || [])].sort((a, b) => a.startYear - b.startYear || a.endYear - b.endYear);
    if (!movements.length) {
      return `
        <section class="card"><h2>年代刻度</h2><p>尚未配置结构化时间线数据。</p></section>`;
    }

    const domain = data.domain || { startYear: -3500, endYear: 2025 };
    const startYear = domain.startYear;
    const endYear = domain.endYear;
    const span = endYear - startYear;
    const periodMap = Object.fromEntries((data.periods || []).map(x => [x.id, x.label]));
    const phaseMap = Object.fromEntries((data.phases || []).map(x => [x.id, x]));
    const periodOptions = data.periods || [{ id: 'all', label: '全部时期' }];
    const regionOptions = data.regions || [
      { id: 'all', label: '全部地区' },
      { id: 'china', label: '中国' },
      { id: 'world', label: '世界其他' }
    ];

    const periodId = periodOptions.some(x => x.id === state.artTimelinePeriod)
      ? state.artTimelinePeriod
      : 'all';
    const regionId = regionOptions.some(x => x.id === state.artTimelineRegion)
      ? state.artTimelineRegion
      : 'all';

    const filtered = movements.filter(item => {
      const periodMatch = periodId === 'all' || item.periodId === periodId;
      const regionMatch = regionId === 'all' || item.region === regionId;
      return periodMatch && regionMatch;
    });
    const selected = filtered.find(item => item.id === state.artTimelineSelected)
      || filtered[0]
      || movements.find(item => item.id === state.artTimelineSelected)
      || movements[0];

    const position = year => Math.max(0, Math.min(100, ((year - startYear) / span) * 100));
    const tickStep = span > 4000 ? 500 : span > 2000 ? 250 : span > 900 ? 100 : 50;
    const formatTick = year => year < 0 ? `前${Math.abs(year)}` : year === 0 ? '元年' : String(year);
    const ticks = [];
    for (let year = Math.ceil(startYear / tickStep) * tickStep; year <= endYear; year += tickStep) {
      ticks.push(year);
    }

    const detailList = (title, items) => items?.length ? `
      <section class="tl-list">
        <h3>${esc(title)}</h3>
        <ul>${items.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
      </section>` : '';

    return `
      <section class="card art-scale-intro">
        <h2>年代刻度 · ${esc(data.title || '中外艺术史')}</h2>
        <p>${esc(data.summary || '')}</p>
      </section>

      <section class="card tl-filters no-print">
        <div class="segmented">
          ${periodOptions.map(x => `
            <button type="button" class="${x.id === periodId ? 'active' : ''}" data-art-timeline-period="${esc(x.id)}">
              ${esc(x.label)}
            </button>`).join('')}
        </div>
        <div class="tl-chip-row">
          ${regionOptions.map(x => `
            <button type="button" class="tl-chip ${x.id === regionId ? 'active' : ''}" data-art-timeline-region="${esc(x.id)}">
              ${esc(x.label)}
            </button>`).join('')}
        </div>
      </section>

      <section class="tl-chart">
        <div class="tl-inner art-tl-inner">
          <div class="tl-grid art-tl-grid tl-axis" aria-hidden="true">
            <span></span>
            <div class="tl-track">
              ${ticks.map(year => `<span class="tl-tick" style="left:${position(year)}%">${formatTick(year)}</span>`).join('')}
            </div>
            <span></span>
          </div>
          <div class="tl-grid art-tl-grid tl-head">
            <span>文明 / 流派 / 朝代</span>
            <span>时间轴</span>
            <span>地区 / 年代</span>
          </div>
          ${filtered.length ? filtered.map(item => {
            const color = phaseMap[item.phaseId]?.color || 'var(--accent)';
            const left = position(item.startYear);
            const width = Math.max(1.2, position(item.endYear) - left);
            return `
              <button type="button" class="tl-grid art-tl-grid tl-row ${selected?.id === item.id ? 'active' : ''}" data-art-timeline-id="${esc(item.id)}">
                <span class="tl-name">
                  <i class="tl-dot" style="background:${esc(color)}"></i>
                  ${esc(item.name)}
                </span>
                <span class="tl-track">
                  <span class="tl-bar" style="left:${left}%;width:${width}%;background:${esc(color)}"></span>
                </span>
                <span class="tl-meta">
                  <em>${item.region === 'china' ? '中国' : '世界'}</em>
                  <span>${esc(item.yearLabel)}</span>
                </span>
              </button>`;
          }).join('') : '<div class="notice tl-empty">当前筛选条件下没有条目。</div>'}
        </div>
      </section>

      ${selected ? `
        <article class="card tl-detail">
          <header class="tl-detail-head">
            <div>
              <span class="source-kind">${esc(periodMap[selected.periodId] || '艺术史专题')}</span>
              <h2>${esc(selected.fullTitle || selected.name)}</h2>
            </div>
            <div class="pill-row">
              <span class="pill exam">${selected.region === 'china' ? '中国' : '世界其他'}</span>
              <span class="pill">${esc(selected.yearLabel)}</span>
              ${phaseMap[selected.phaseId] ? `<span class="pill">${esc(phaseMap[selected.phaseId].label)}</span>` : ''}
            </div>
          </header>
          <div class="grid cols-3">
            ${detailList('代表人物 / 主体', selected.people)}
            ${detailList('代表作品 / 现象', selected.works)}
            ${detailList('史论要点', selected.evaluation)}
          </div>
        </article>` : ''}

      <section class="card">
        <h2>资料依据与使用边界</h2>
        <p class="source-note">年代为常见教学分期，流派、朝代和地域之间存在重叠；具体作品断代、作者归属和历史事件年份在答题时应优先核对指定教材与馆藏记录。</p>
        <div class="source-list">
          ${(data.sources || []).map(source => `
            <div class="source-item">
              <span class="source-kind">来源</span>
              <strong>${esc(source.title)}</strong>
              <p>${esc(source.note)}</p>
              <a class="source-reference" href="${esc(source.url)}" target="_blank" rel="noreferrer">打开资料</a>
            </div>`).join('')}
        </div>
      </section>
    `;
  }

  function externalMindmapView() {
    const rawTrees = MINDMAP_TREES.trees || [];
    const trees = rawTrees.filter(x => x.tree && ((x.tree.sections || []).length || (x.tree.groups || []).length));
    const active = trees.find(x => x.id === state.mapCollection) || trees[0] || null;
    const registered = D.mindmaps?.collections || [];
    return `
      <section class="card map-summary">
        <div>
          <span class="source-kind">外部复习资料</span>
          <strong>${esc(active?.title || '外部考研资料结构化导图')}</strong>
          <p>这里展示外部复习资料本身解析出的导图树；未完成结构化的资料仅保留书名与页码索引，不贴扫描位图。</p>
        </div>
        <div class="map-count">${trees.length} 份结构化导图</div>
      </section>
      ${trees.length > 1 ? `
        <div class="segmented map-tabs no-print">
          ${trees.map(x => `
            <button type="button" class="${x.id === active?.id ? 'active' : ''}" data-map-collection="${esc(x.id)}">${esc(x.title || x.id)}</button>
          `).join('')}
        </div>` : ''}
      ${active ? renderMindTree(active.tree, { compact: true }) : `
        <section class="card">
          <h2>尚无已完成结构化的外部导图树</h2>
          <p>以下为已登记的外部导图资料，需完成结构化校对后才会在本页显示：</p>
          <ul>${registered.map(c => `<li><strong>${esc(c.title)}</strong>（${esc(String(c.expectedPages || '—'))} 页）：${esc(c.sourceTitle || '')}</li>`).join('') || '<li>暂无登记资料</li>'}</ul>
        </section>`}
      ${registered.length && active ? `
        <section class="card">
          <h2>其余已登记但未结构化的外部资料</h2>
          <p>仅保留来源索引，避免把未校对的扫描页当作已解析内容展示：</p>
          <ul>${registered.filter(c => !trees.some(t => t.id === c.id)).map(c => `<li><strong>${esc(c.title)}</strong> · ${esc(String(c.expectedPages || '—'))} 页 · ${esc(c.sourceTitle || '')}</li>`).join('')}</ul>
        </section>` : ''}`;
  }

  function examResourceButtons() {
    return `
      <div class="segmented">
        <button type="button" data-exam-tab="maps">资料导图</button>
        <button type="button" data-exam-tab="priority">章节题量</button>
      </div>`;
  }

  const DOC_SHORT_TAG = {
    e7fdb836c0: '中国工艺题库',
    '05cd3028c3': '现代设计题库·混编版',
    '7987a04e5b': '现代设计题库·真题版',
    '89042e46ee': '现代设计题库·第2版'
  };

  function mindmapChapterPriority(subject, limit = 5) {
    const counts = new Map();
    QUESTIONS.forEach(q => {
      if (q.subject !== subject || !q.chapter) return;
      const chapter = String(q.chapter).trim();
      const docTag = DOC_SHORT_TAG[q.sourceDocId] || sourceRefsOf(q)[0]?.shortTitle || q.sourceDocId || '未知底本';
      const key = `${q.sourceDocId}||${chapter}`;
      if (!counts.has(key)) counts.set(key, { label: `${docTag}｜${chapter}`, count: 0 });
      counts.get(key).count += 1;
    });
    return [...counts.values()]
      .sort((a, b) => b.count - a.count || a.label.localeCompare(b.label, 'zh-Hans-CN'))
      .slice(0, limit)
      .map(item => [item.label, item.count]);
  }

  function mindmapPriorityView() {
    if (!QUESTIONS.length) return '';

    const groups = [
      ['china', '中国工艺美术史'],
      ['world', '世界现代设计史']
    ].map(([subject, title]) => ({ title, rows: mindmapChapterPriority(subject) }))
      .filter(group => group.rows.length);
    if (!groups.length) return '';

    const maxCount = Math.max(...groups.flatMap(group => group.rows.map(([, count]) => count)), 1);
    return `
      <section class="card map-priority no-print">
        <div class="map-section-head">
          <div>
            <h2>结构化优先级</h2>
            <p>按「底本｜完整章名」分开统计题量：4 套底本的同号/同名章节不合并计数（避免跨书与版次混淆）；未标原章的题目不计入此榜。如需跨底本按主题归并刷题，请用题库页「框架单元」筛选。</p>
          </div>
        </div>
        <div class="grid cols-2">
          ${groups.map(group => `
            <div class="map-priority-group">
              <h3>${esc(group.title)}</h3>
              ${group.rows.map(([chapter, count]) => `
                <div class="priority-row">
                  <span class="priority-label">${esc(chapter)}</span>
                  <span class="priority-track"><i style="width:${Math.max(8, count / maxCount * 100)}%"></i></span>
                  <em>${count}</em>
                </div>`).join('')}
            </div>`).join('')}
        </div>
      </section>`;
  }

  function sourcesView() {
    const sourceGroups = examSourceGroups();
    const academic = D.academicSources;
    const academicHtml = academic ? `
      <section class="card source-academic">
        <h2>学术译本优先级</h2>
        <p class="source-principle">${esc(academic.principle)}</p>
        <div class="academic-tiers">
          ${academic.tiers.map((tier) => `
            <article class="academic-tier">
              <span class="source-kind">${esc(tier.title)}</span>
              <p>${esc(tier.use)}</p>
            </article>`).join("")}
        </div>
        <div class="source-list">
          ${academic.works.map((work) => {
            const metaParts = [
              work.originalTitle,
              work.author,
              work.translators ? `${work.translators}译` : '',
              work.publication,
              work.isbn ? `ISBN ${work.isbn}` : ''
            ].filter(Boolean);
            return `
            <div class="source-item">
              <span class="source-kind">${esc(work.category)}</span>
              <strong>${esc(work.title)}</strong>
              <p class="source-meta">${metaParts.map(x => esc(x)).join('｜')}</p>
              <p>${esc(work.note)}</p>
              <a class="source-reference" href="${esc(work.url)}" target="_blank" rel="noreferrer">版本/馆藏核验</a>
            </div>`;
          }).join("")}
        </div>
        <div class="academic-workflow">
          <h3>扫描导图重构流程</h3>
          <ol>${academic.workflow.map((step) => `<li>${esc(step)}</li>`).join("")}</ol>
        </div>
        <div class="source-list">
          ${academic.tools.map((tool) => `
            <div class="source-item">
              <span class="source-kind">论文工具</span>
              <strong>${esc(tool.title)}</strong>
              <p>${esc(tool.note)}</p>
              <a class="source-reference" href="${esc(tool.url)}" target="_blank" rel="noreferrer">查看项目</a>
            </div>`).join("")}
        </div>
      </section>` : "";
    return `
      <div class="page-head">
        <h1>资料来源与数据边界</h1>
        <p>题后院校年份是原书收录的真题来源；底本出处记录书目名称、PDF/OCR 物理页码和资料形态。本机绝对路径不作为来源展示。</p>
      </div>
      ${academicHtml}
      ${sourceGroups.length ? `
        <section class="card">
          <h2>题库影印与文本底本</h2>
          ${sourceGroups.map(x => `
            <div class="source-item">
              <span class="source-kind">${esc(x.mediumLabel || '题库底本')}</span>
              <strong>${esc(x.title || x.shortTitle)}</strong>
              ${x.originalWork ? `<p class="source-original">对应教材：${esc(x.originalWork)}</p>` : ''}
              <p>去重题目来源关联 ${x.count} 条${x.pageRange ? `；${esc(x.pageRange)}` : ''}。页码按题目起始位置对应的 PDF 物理页记录。</p>
              ${x.note ? `<p class="source-note">${esc(x.note)}</p>` : ''}
              ${x.urls.length ? x.urls.map(url => `
                <a class="source-reference" href="${esc(url)}" target="_blank" rel="noreferrer">公开书目/商品页核验</a>
              `).join('') : ''}
            </div>`).join('')}
        </section>` : ''}
      <section class="card">
        <h2>底本与资料说明</h2>
        ${D.sources.local.map(x => `
          <div class="source-item">
            <span class="source-kind">${esc(x.kind || '资料集合')}</span><strong>${esc(x.title)}</strong>
            <p>${esc(x.note)}</p>
            ${x.locator ? `<p class="source-locator">${esc(x.locator)}</p>` : ''}
          </div>`).join('')}
      </section>
      <section class="card">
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
    'world-board': worldBoardView,
    art: artView,
    compare: compareView,
    atlas: atlasView,
    exchange: exchangeLinksView,
    framework: frameworkView,
    theory: designTheoryView,
    'art-theory': artTheoryView,
    exam: examView,
    sources: sourcesView
  };

  function updateBackToTop() {
    const button = $('#backToTop');
    if (!button) return;
    button.hidden = state.route !== 'exam' || window.scrollY < 480;
  }

  function updateChrome() {
    let activeNav = null;
    const activeRouteMap = { 'world-board': 'history', atlas: 'compare', exchange: 'compare' };
    const activeRoute = activeRouteMap[state.route] || state.route;
    document.querySelectorAll('.sidebar [data-route]').forEach(btn => {
      const active = btn.dataset.route === activeRoute;
      btn.classList.toggle('active', active);
      if (active) activeNav = btn;
    });
    if (activeNav && window.matchMedia('(max-width: 920px)').matches) {
      activeNav.scrollIntoView({ block: 'nearest', inline: 'center' });
    }
    const done = QUESTIONS.filter(isAnswered).length;
    $('#topStat').textContent = `学习记录 ${done}/${QUESTIONS.length}`;
    updateBackToTop();
  }

  function canonicalRoute() {
    let nextHash = `#/${state.route}`;
    if (state.route === 'art-timeline') {
      state.artFrameworkMode = 'scale';
      state.route = 'art';
      nextHash = '#/art';
    } else if (state.route === 'timeline') {
      state.subject = 'world';
      state.frameworkMode = (MOVEMENT_TIMELINE.movements || []).length ? 'movements' : 'styles';
      state.route = 'framework';
      nextHash = '#/framework';
    } else if (state.route === 'maps') {
      state.examTab = 'maps';
      state.route = 'exam';
      nextHash = '#/exam';
    }
    if (location.hash !== nextHash) history.replaceState(null, '', nextHash);
  }

  function centerArtAxisOnSelection() {
    if (state.route !== 'art') return;
    const scroller = document.querySelector('[data-art-axis-scroll]');
    if (!scroller || scroller.classList.contains('fit')) return;
    const cx = Number(scroller.dataset.centerX);
    if (!Number.isFinite(cx) || cx <= 0) return;
    const maxLeft = Math.max(0, scroller.scrollWidth - scroller.clientWidth);
    scroller.scrollLeft = Math.max(0, Math.min(maxLeft, Math.round(cx - scroller.clientWidth / 2)));
  }

  function render() {
    canonicalRoute();
    if (!views[state.route]) state.route = 'home';
    $('#view').innerHTML = `<div class="page-stack" data-route="${esc(state.route)}">${views[state.route]()}</div>`;
    updateChrome();
    centerArtAxisOnSelection();
  }

  function go(route) {
    state.route = route;
    if (location.hash !== `#/${route}`) location.hash = `#/${route}`;
    render();
  }

  document.addEventListener('click', event => {
    const routeBtn = event.target.closest('button[data-route], a[data-route], button[data-go], a[data-go]');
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

    const artPeriodBtn = event.target.closest('[data-art-period]');
    if (artPeriodBtn) {
      state.artPeriodId = artPeriodBtn.dataset.artPeriod;
      render();
      return;
    }

    const artFwModeBtn = event.target.closest('[data-art-fw-mode]');
    if (artFwModeBtn) {
      state.artFrameworkMode = artFwModeBtn.dataset.artFwMode;
      render();
      return;
    }

    const artAxisRegionBtn = event.target.closest('[data-art-axis-region]');
    if (artAxisRegionBtn) {
      state.artAxisRegion = artAxisRegionBtn.dataset.artAxisRegion;
      state.artAxisSelected = null;
      render();
      return;
    }

    const artAxisPeriodBtn = event.target.closest('[data-art-axis-period]');
    if (artAxisPeriodBtn) {
      state.artAxisPeriod = artAxisPeriodBtn.dataset.artAxisPeriod;
      if (state.artAxisPeriod !== 'all') state.artPeriodId = state.artAxisPeriod;
      state.artAxisSelected = null;
      render();
      return;
    }

    const artAxisFocusPeriodBtn = event.target.closest('[data-art-axis-focus-period]');
    if (artAxisFocusPeriodBtn) {
      state.artAxisPeriod = artAxisFocusPeriodBtn.dataset.artAxisFocusPeriod;
      state.artPeriodId = state.artAxisPeriod;
      state.artAxisSelected = null;
      state.artFrameworkMode = 'axis';
      render();
      return;
    }

    const artFwOpenPeriodBtn = event.target.closest('[data-art-fw-open-period]');
    if (artFwOpenPeriodBtn) {
      state.artPeriodId = artFwOpenPeriodBtn.dataset.artFwOpenPeriod;
      state.artFrameworkMode = 'detail';
      render();
      return;
    }

    const artAxisFitBtn = event.target.closest('[data-art-axis-fit]');
    if (artAxisFitBtn) {
      state.artAxisFit = state.artAxisFit === false;
      render();
      return;
    }

    const artNodeBtn = event.target.closest('[data-art-node]');
    if (artNodeBtn) {
      const targetId = artNodeBtn.dataset.artNode;
      const movement = (D.artTimeline?.movements || []).find(m => m.id === targetId);
      if (movement) {
        state.artAxisSelected = targetId;
        state.artPeriodId = movement.periodId;
        render();
      }
      return;
    }

    const comparePresetBtn = event.target.closest('[data-compare-year]');
    if (comparePresetBtn) {
      state.compareYear = Number(comparePresetBtn.dataset.compareYear);
      state.compareLoaded = true;
      render();
      return;
    }

    const compareApplyBtn = event.target.closest('[data-compare-apply]');
    if (compareApplyBtn) {
      const raw = Number(document.querySelector('#compareYearInput')?.value);
      if (Number.isFinite(raw)) {
        state.compareYear = Math.max(-3400, Math.min(2024, Math.trunc(raw)));
        state.compareLoaded = true;
        render();
      }
      return;
    }

    const compareLoadBtn = event.target.closest('[data-compare-load]');
    if (compareLoadBtn) {
      state.compareLoaded = true;
      render();
      return;
    }

    const atlasScopeBtn = event.target.closest('[data-atlas-scope]');
    if (atlasScopeBtn) {
      const scope = atlasScopeBtn.dataset.atlasScope;
      const scopeLinks = scope === 'world' ? D.atlas.worldLinks : D.atlas.links;
      state.atlasScope = scope;
      state.atlasId = scopeLinks[0]?.id;
      state.atlasLoaded = false;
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

    const qbBatchBtn = event.target.closest('[data-qb-batch]');
    if (qbBatchBtn) {
      const ids = Object.keys(state.examSelected || {});
      if (ids.length) {
        applyMarks(ids, qbBatchBtn.dataset.qbBatch);
        state.examSelected = {};
        state.examNotice = {
          kind: 'ok',
          text: qbBatchBtn.dataset.qbBatch === 'clear'
            ? `已清除 ${ids.length} 道题的标记。`
            : `已将 ${ids.length} 道题${qbBatchBtn.dataset.qbBatch === 'wrong' ? '标为错题' : '标为已掌握'}并保存到本机。`
        };
        render();
      }
      return;
    }

    const qbDeselectBtn = event.target.closest('[data-qb-deselect]');
    if (qbDeselectBtn) {
      state.examSelected = {};
      const host = document.getElementById('qbBatchBarHost');
      if (host) host.innerHTML = qbBatchBarHtml();
      document.querySelectorAll('tr.qb-row.is-selected').forEach(tr => {
        tr.classList.remove('is-selected');
        const cb = tr.querySelector('[data-qb-check]');
        if (cb) cb.checked = false;
      });
      syncQbMasterCheckbox();
      return;
    }

    const qbPageBtn = event.target.closest('[data-qb-page]');
    if (qbPageBtn) {
      if (qbPageBtn.disabled) return;
      const total = Math.max(1, Math.ceil(qbFilteredQuestions().length / (state.examPageSize || 40)));
      const val = qbPageBtn.dataset.qbPage;
      if (val === 'prev') state.examPage = Math.max(1, state.examPage - 1);
      else if (val === 'next') state.examPage = Math.min(total, state.examPage + 1);
      else state.examPage = Math.min(total, Math.max(1, Number(val) || 1));
      refreshCompactResults();
      document.querySelector('.qb-panel')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      return;
    }

    if (event.target.closest('[data-qb-expand-page]')) {
      const { pageItems } = qbPageSlice(qbFilteredQuestions());
      pageItems.forEach(q => { state.examExpanded[q.id] = true; });
      refreshCompactResults();
      return;
    }

    if (event.target.closest('[data-qb-collapse-all]')) {
      state.examExpanded = {};
      refreshCompactResults();
      return;
    }

    const qbExpandBtn = event.target.closest('[data-qb-expand]');
    if (qbExpandBtn) {
      const id = qbExpandBtn.dataset.qbExpand;
      if (state.examExpanded[id]) delete state.examExpanded[id];
      else state.examExpanded[id] = true;
      const host = document.getElementById('qbResultsHost');
      if (host) {
        const ctx = compactFilterContext();
        host.innerHTML = qbResultsHtml(ctx.filterTypes, ctx.counts);
        syncQbMasterCheckbox();
      }
      if (event.detail === 0) document.querySelector(`.qb-stem-btn[data-qb-expand="${CSS.escape(id)}"]`)?.focus({ preventScroll: true });
      return;
    }

    const qbMarkOneBtn = event.target.closest('[data-qb-mark-one]');
    if (qbMarkOneBtn) {
      applyMarks([qbMarkOneBtn.dataset.qid], qbMarkOneBtn.dataset.qbMarkOne);
      state.examNotice = { kind: 'ok', text: '已更新该题标记并保存到本机。' };
      render();
      return;
    }

    if (event.target.closest('[data-qb-random]')) {
      runRandomQuiz();
      return;
    }

    if (event.target.closest('[data-qb-exit-random]')) {
      state.examRandomIds = null;
      state.examMode = 'list';
      render();
      return;
    }

    if (event.target.closest('[data-qb-clear-search]')) {
      state.examQuery = '';
      state.examPage = 1;
      const input = document.getElementById('qbSearchInput');
      if (input) input.value = '';
      refreshCompactResults();
      input?.focus();
      return;
    }

    if (event.target.closest('[data-qb-reset-filters]')) {
      state.examQuery = '';
      state.examType = 'all';
      state.examMarkFilter = 'all';
      state.examSort = 'default';
      state.examPage = 1;
      render();
      return;
    }

    if (event.target.closest('[data-progress-export]')) {
      exportProgressFile();
      return;
    }

    if (event.target.closest('[data-progress-import]')) {
      document.getElementById('progressImportFile')?.click();
      return;
    }

    if (event.target.closest('[data-notice-close]')) {
      state.examNotice = null;
      const slot = document.getElementById('qbNoticeSlot');
      if (slot) slot.innerHTML = '';
      return;
    }

    const typeBtn = event.target.closest('[data-qtype]');
    if (typeBtn) {
      state.examType = typeBtn.dataset.qtype;
      state.examPage = 1;
      if (state.examMode === 'list') refreshCompactResults();
      else render();
      if (state.examMode === 'list') {
        document.querySelectorAll('.qb-types [data-qtype]').forEach(b => {
          b.classList.toggle('active', b.dataset.qtype === state.examType);
        });
      }
      return;
    }

    const examModeBtn = event.target.closest('[data-exam-mode]');
    if (examModeBtn) {
      state.examMode = examModeBtn.dataset.examMode;
      state.examRandomIds = null;
      state.examPage = 1;
      render();
      return;
    }

    const examAnswersBtn = event.target.closest('[data-exam-answers]');
    if (examAnswersBtn) {
      state.examAnswers = examAnswersBtn.dataset.examAnswers === 'show';
      render();
      return;
    }

    const printBtn = event.target.closest('[data-print]');
    if (printBtn) {
      window.print();
      return;
    }

    const backToTopBtn = event.target.closest('#backToTop');
    if (backToTopBtn) {
      window.scrollTo({ top: 0, behavior: 'smooth' });
      return;
    }

    const frameworkModeBtn = event.target.closest('[data-framework-mode]');
    if (frameworkModeBtn) {
      state.frameworkMode = frameworkModeBtn.dataset.frameworkMode;
      if (state.frameworkMode === 'styles' || state.frameworkMode === 'movements') state.subject = 'world';
      if (state.frameworkMode !== 'list') state.frameworkHighlightIndex = null;
      render();
      return;
    }

    const subjectBtn = event.target.closest('[data-subject]');
    if (subjectBtn) {
      state.subject = subjectBtn.dataset.subject;
      state.frameworkHighlightIndex = null;
      if (state.subject === 'china' && (state.frameworkMode === 'styles' || state.frameworkMode === 'movements')) state.frameworkMode = 'panorama';
      render();
      return;
    }

    const styleFitBtn = event.target.closest('[data-style-fit]');
    if (styleFitBtn) {
      state.designStyleFit = state.designStyleFit === false;
      render();
      return;
    }

    const styleJumpUnitBtn = event.target.closest('[data-style-jump-unit]');
    if (styleJumpUnitBtn) {
      const idx = Number(styleJumpUnitBtn.dataset.styleJumpUnit);
      state.subject = 'world';
      state.frameworkMode = 'list';
      state.frameworkHighlightIndex = idx;
      render();
      requestAnimationFrame(() => {
        document.getElementById(`fw-list-unit-${idx}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
      });
      return;
    }

    const styleJumpMovementBtn = event.target.closest('[data-style-jump-movement]');
    if (styleJumpMovementBtn) {
      state.subject = 'world';
      state.frameworkMode = 'movements';
      state.timelineChapter = 'all';
      state.timelineRegion = 'all';
      state.timelineSelected = styleJumpMovementBtn.dataset.styleJumpMovement;
      state.frameworkHighlightIndex = null;
      if (state.route !== 'framework') go('framework'); else render();
      requestAnimationFrame(() => {
        document.querySelector('.tl-detail')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
      return;
    }

    const movementJumpStyleBtn = event.target.closest('[data-movement-jump-style]');
    if (movementJumpStyleBtn) {
      state.subject = 'world';
      state.frameworkMode = 'styles';
      state.designStyleSelected = movementJumpStyleBtn.dataset.movementJumpStyle;
      state.frameworkHighlightIndex = null;
      if (state.route !== 'framework') go('framework'); else render();
      requestAnimationFrame(() => {
        document.querySelector('.ds-axis-board')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
      return;
    }

    const gotoUnitBtn = event.target.closest('[data-goto-unit]');
    if (gotoUnitBtn) {
      const info = UNIT_INDEX_MAP.get(gotoUnitBtn.dataset.gotoUnit);
      if (info) {
        state.subject = info.subject;
        state.frameworkMode = 'list';
        state.frameworkHighlightIndex = info.index;
        if (state.route !== 'framework') go('framework'); else render();
        requestAnimationFrame(() => {
          document.getElementById(`fw-list-unit-${info.index}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
        });
      }
      return;
    }

    const gotoWorldPeriodBtn = event.target.closest('[data-goto-world-period]');
    if (gotoWorldPeriodBtn) {
      state.periodId = gotoWorldPeriodBtn.dataset.gotoWorldPeriod;
      go('history');
      return;
    }

    const gotoArtPeriodBtn = event.target.closest('[data-goto-art-period]');
    if (gotoArtPeriodBtn) {
      state.artPeriodId = gotoArtPeriodBtn.dataset.gotoArtPeriod;
      go('art');
      return;
    }

    const exchangeJumpBtn = event.target.closest('[data-exchange-jump]');
    if (exchangeJumpBtn) {
      document.getElementById(`exchange-card-${exchangeJumpBtn.dataset.exchangeJump}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      return;
    }

    const listStyleBtn = event.target.closest('[data-list-style]');
    if (listStyleBtn) {
      state.subject = 'world';
      state.frameworkMode = 'styles';
      state.designStyleSelected = listStyleBtn.dataset.listStyle;
      render();
      requestAnimationFrame(() => {
        document.querySelector('.ds-axis-board')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
      return;
    }

    const styleTarget = event.target.closest('[data-style-node], [data-style-card]');
    if (styleTarget) {
      state.designStyleSelected = styleTarget.dataset.styleNode || styleTarget.dataset.styleCard;
      const wasCard = Boolean(styleTarget.dataset.styleCard);
      render();
      if (wasCard) {
        requestAnimationFrame(() => {
          document.querySelector('.ds-axis-board')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
        });
      }
      return;
    }

    const examTabBtn = event.target.closest('[data-exam-tab]');
    if (examTabBtn) {
      state.examTab = examTabBtn.dataset.examTab;
      render();
      return;
    }

    const mapCollectionBtn = event.target.closest('[data-map-collection]');
    if (mapCollectionBtn) {
      state.mapCollection = mapCollectionBtn.dataset.mapCollection;
      render();
      return;
    }

    const timelineChapterBtn = event.target.closest('[data-timeline-chapter]');
    if (timelineChapterBtn) {
      state.timelineChapter = timelineChapterBtn.dataset.timelineChapter;
      state.timelineSelected = null;
      render();
      return;
    }

    const timelineRegionBtn = event.target.closest('[data-timeline-region]');
    if (timelineRegionBtn) {
      state.timelineRegion = timelineRegionBtn.dataset.timelineRegion;
      state.timelineSelected = null;
      render();
      return;
    }

    const timelineRowBtn = event.target.closest('[data-timeline-id]');
    if (timelineRowBtn) {
      state.timelineSelected = timelineRowBtn.dataset.timelineId;
      render();
      return;
    }

    const artTimelinePeriodBtn = event.target.closest('[data-art-timeline-period]');
    if (artTimelinePeriodBtn) {
      state.artTimelinePeriod = artTimelinePeriodBtn.dataset.artTimelinePeriod;
      state.artTimelineSelected = null;
      render();
      return;
    }

    const artTimelineRegionBtn = event.target.closest('[data-art-timeline-region]');
    if (artTimelineRegionBtn) {
      state.artTimelineRegion = artTimelineRegionBtn.dataset.artTimelineRegion;
      state.artTimelineSelected = null;
      render();
      return;
    }

    const artTimelineRowBtn = event.target.closest('[data-art-timeline-id]');
    if (artTimelineRowBtn) {
      state.artTimelineSelected = artTimelineRowBtn.dataset.artTimelineId;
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

  document.addEventListener('keydown', event => {
    if (event.key === 'Enter' && event.target.id === 'compareYearInput') {
      event.preventDefault();
      document.querySelector('[data-compare-apply]')?.click();
    }
    if ((event.key === 'Enter' || event.key === ' ') && event.target.closest?.('[data-art-node], [data-style-node], [data-style-card]')) {
      event.preventDefault();
      const el = event.target.closest('[data-art-node], [data-style-node], [data-style-card]');
      el.dispatchEvent(new MouseEvent('click', { bubbles: true }));
    }
    if (event.key === '/' && !event.metaKey && !event.ctrlKey && !event.altKey) {
      const tag = document.activeElement?.tagName || '';
      const search = document.getElementById('qbSearchInput');
      if (search && !/INPUT|TEXTAREA|SELECT/.test(tag)) {
        event.preventDefault();
        search.focus();
      }
    }
    if (event.target && event.target.id === 'qbSearchInput' && event.key === 'Escape') {
      event.preventDefault();
      if (state.examQuery) {
        state.examQuery = '';
        event.target.value = '';
        state.examPage = 1;
        refreshCompactResults();
      } else {
        event.target.blur();
      }
    }
  });

  document.addEventListener('input', event => {
    if (event.target && event.target.id === 'qbSearchInput') {
      state.examQuery = event.target.value;
      state.examPage = 1;
      refreshCompactResults();
    }
  });

  document.addEventListener('change', event => {
    const el = event.target;
    if (!el) return;
    if (el.matches('[data-qb-check]')) {
      const id = el.dataset.qbCheck;
      if (el.checked) state.examSelected[id] = true;
      else delete state.examSelected[id];
      el.closest('tr.qb-row')?.classList.toggle('is-selected', el.checked);
      const host = document.getElementById('qbBatchBarHost');
      if (host) host.innerHTML = qbBatchBarHtml();
      syncQbMasterCheckbox();
      return;
    }
    if (el.matches('[data-qb-check-all]')) {
      const { pageItems } = qbPageSlice(qbFilteredQuestions());
      pageItems.forEach(q => {
        if (el.checked) state.examSelected[q.id] = true;
        else delete state.examSelected[q.id];
      });
      const batchHost = document.getElementById('qbBatchBarHost');
      if (batchHost) batchHost.innerHTML = qbBatchBarHtml();
      pageItems.forEach(q => {
        const cb = document.querySelector(`[data-qb-check="${CSS.escape(q.id)}"]`);
        if (cb) {
          cb.checked = el.checked;
          cb.closest('tr.qb-row')?.classList.toggle('is-selected', el.checked);
        }
      });
      syncQbMasterCheckbox();
      return;
    }
    if (el.matches('[data-qb-mark-filter]')) {
      state.examMarkFilter = el.value;
      state.examPage = 1;
      refreshCompactResults();
      return;
    }
    if (el.matches('[data-qb-unit-filter]')) {
      state.examUnitFilter = el.value;
      state.examPage = 1;
      refreshCompactResults();
      return;
    }
    if (el.matches('[data-qb-sort]')) {
      state.examSort = el.value;
      state.examPage = 1;
      refreshCompactResults();
      return;
    }
    if (el.matches('[data-qb-page-size]')) {
      state.examPageSize = Number(el.value) || 40;
      state.examPage = 1;
      refreshCompactResults();
      return;
    }
    if (el.id === 'progressImportFile') {
      const file = el.files && el.files[0];
      el.value = '';
      importProgressFile(file);
    }
  });

  window.addEventListener('hashchange', () => {
    const route = location.hash.replace(/^#\//, '');
    if (route && route !== state.route) {
      state.route = route;
      render();
    }
  });

  window.addEventListener('scroll', updateBackToTop, { passive: true });

  document.getElementById('app').innerHTML = shell();
  const initialRoute = location.hash.replace(/^#\//, '');
  if (initialRoute) state.route = initialRoute;
  render();
})();
