/* 滚动回归测试：做题目时页面不能被拽回顶部；浮层关掉后滚动锁一定要解开。
 *
 * 直接从 web/index.html 里抠出真实的那几个函数来跑，测的就是线上那份代码，
 * 不用起服务、不用浏览器。
 *
 * 用法：
 *     node _test_scroll.js
 */
const fs = require("fs");
const path = require("path");

const FILE = path.join(__dirname, "web", "index.html");
const src = fs.readFileSync(FILE, "utf8");
let ok = true;

function show(name, cond, detail) {
  ok = ok && !!cond;
  console.log((cond ? "[PASS] " : "[FAIL] ") + name + (detail ? "  " + detail : ""));
}

/* 按大括号配对，从页面里抠出函数源码 */
function grab(name) {
  const start = src.indexOf("function " + name + "(");
  if (start < 0) throw new Error("页面里找不到函数 " + name);
  const open = src.indexOf("{", start);
  let depth = 0, end = -1;
  for (let i = open; i < src.length; i++) {
    if (src[i] === "{") depth++;
    else if (src[i] === "}") { depth--; if (depth === 0) { end = i; break; } }
  }
  if (end < 0) throw new Error("函数 " + name + " 没抠完整");
  return src.slice(start, end + 1);
}

const viewKeySrc = grab("viewKeyOf");
const renderSrc = grab("render");
const lockSrc = grab("syncScrollLock");

/* ---- 搭一个够用的假浏览器环境，把真实函数塞进去跑 ---- */
function makeEnv(stack, quiz, PAD) {
  const scrollCalls = [];
  const bodyClasses = new Set();
  const cls = {
    add: (c) => bodyClasses.add(c),
    remove: (c) => bodyClasses.delete(c),
    toggle: (c, on) => {
      if (on === undefined) on = !bodyClasses.has(c);
      if (on) bodyClasses.add(c); else bodyClasses.delete(c);
      return on;
    },
    contains: (c) => bodyClasses.has(c)
  };
  const doc = { body: { classList: cls }, querySelector: () => null };
  const win = {
    scrollY: 0, pageYOffset: 0,
    scrollTo(x, y) { scrollCalls.push([x, y]); this.scrollY = y; this.pageYOffset = y; }
  };
  const els = { "#app": { innerHTML: "", hidden: false }, "#viewer": { hidden: true }, "#labbox": { hidden: true } };
  const $ = (sel) => els[sel] || { hidden: true, innerHTML: "" };
  const code = [
    "let lastViewKey = null;",
    "const stack = arguments0.stack, quiz = arguments0.quiz, PAD = arguments0.PAD;",
    "const window = arguments0.window, document = arguments0.document, $ = arguments0.$;",
    "const LOADING = false;",
    "function current(){ return stack[stack.length-1] || { page: 'home' }; }",
    "function viewHome(){return ''} function viewBook(){return ''} function viewUnits(){return ''}",
    "function viewQuiz(){return ''} function viewResult(){return ''} function viewWrong(){return ''}",
    "function viewReport(){return ''} function viewMe(){return ''} function viewParent(){return ''}",
    "function bindQuiz(){} function padRestore(){} function padSyncQ(){}",
    viewKeySrc, lockSrc, renderSrc,
    "return { render: render, viewKeyOf: viewKeyOf, syncScrollLock: syncScrollLock, scrollCalls: arguments0.scrollCalls, bodyClasses: arguments0.bodyClasses };"
  ].join("\n");
  const args = { stack, quiz, PAD, window: win, document: doc, $, scrollCalls, bodyClasses };
  const api = new Function("arguments0", code)(args);
  api.els = els;
  api.window = win;
  return api;
}

/* ---- 1 同一页里重渲染，滚动位置要留着 ---- */
{
  const stack = [{ page: "quiz" }];
  const quiz = { uid: "u1-1", idx: 0, items: [] };
  const PAD = { full: false };
  const api = makeEnv(stack, quiz, PAD);

  api.render();                                   // 第一次进入答题页
  show("第一次进页面回到顶部", api.scrollCalls[api.scrollCalls.length - 1][1] === 0,
       JSON.stringify(api.scrollCalls));

  api.window.scrollY = 600;                       // 孩子滑到下面看题
  api.scrollCalls.length = 0;
  api.render();                                   // 答题后重渲染
  show("同一题重渲染后滚动位置不被拽回顶部",
       api.scrollCalls.length === 1 && api.scrollCalls[0][1] === 600, JSON.stringify(api.scrollCalls));
}

/* ---- 2 换题 / 换页面才回顶部 ---- */
{
  const stack = [{ page: "quiz" }];
  const quiz = { uid: "u1-1", idx: 0, items: [] };
  const PAD = { full: false };
  const api = makeEnv(stack, quiz, PAD);

  api.render();
  api.window.scrollY = 600;
  api.scrollCalls.length = 0;
  quiz.idx = 1;                                   // 换到下一题
  api.render();
  show("换到下一题回到顶部", api.scrollCalls.length === 1 && api.scrollCalls[0][1] === 0,
       JSON.stringify(api.scrollCalls));

  api.window.scrollY = 400;
  api.scrollCalls.length = 0;
  stack.push({ page: "home" });                   // 换页面
  api.render();
  show("换页面回到顶部", api.scrollCalls.length === 1 && api.scrollCalls[0][1] === 0,
       JSON.stringify(api.scrollCalls));
}

/* ---- 3 视图键：同题同键，换题换键 ---- */
{
  const stack = [{ page: "quiz" }];
  const quiz = { uid: "u1-1", idx: 0, items: [] };
  const api = makeEnv(stack, quiz, { full: false });
  const k1 = api.viewKeyOf();
  quiz.idx = 1;
  const k2 = api.viewKeyOf();
  quiz.idx = 0;
  const k3 = api.viewKeyOf();
  show("同一题视图键相同", k1 === k3, k1 + " / " + k3);
  show("换题视图键不同", k1 !== k2, k1 + " / " + k2);
}

/* ---- 4 滚动锁：浮层开着锁住，关掉一定解锁 ---- */
{
  const stack = [{ page: "wrong" }];
  const quiz = null;
  const PAD = { full: false };
  const api = makeEnv(stack, quiz, PAD);
  const els = api.els;
  els["#viewer"].hidden = false;
  els["#labbox"].hidden = false;

  api.syncScrollLock();
  show("浮层开着时锁住滚动", api.bodyClasses.has("no-scroll"));

  els["#viewer"].hidden = true;
  api.syncScrollLock();
  show("只关一个浮层还锁着（另一个还开着）", api.bodyClasses.has("no-scroll"));

  els["#labbox"].hidden = true;
  api.syncScrollLock();
  show("浮层都关掉后恢复滚动", !api.bodyClasses.has("no-scroll"));

  PAD.full = true;
  api.syncScrollLock();
  show("草稿板全屏时锁住滚动", api.bodyClasses.has("no-scroll"));

  PAD.full = false;
  api.syncScrollLock();
  show("草稿板收起后恢复滚动", !api.bodyClasses.has("no-scroll"));
}

/* ---- 5 源码里不能再有"每次都回顶部"的写法 ---- */
{
  const bare = renderSrc.match(/window\.scrollTo\(0, 0\)/g) || [];
  show("render 里只有换页面时才回顶部", bare.length === 1, "出现 " + bare.length + " 次");
  show("render 里同视图会恢复滚动位置", /window\.scrollTo\(0, keepY\)/.test(renderSrc));
  show("答完会把反馈滚进视野", /scrollQuizFeedback\(\)/.test(src));
  show("反馈滚动用 nearest，不会整页乱跳", /block:\s*"nearest"/.test(src));
  show("实验弹层也纳入返回键", /if \(!\$\("#labbox"\)\.hidden\) \{ closeLab\(true\); return; \}/.test(src));
  show("关闭实验时会退掉占用的历史", /function closeLab\(fromPop\)/.test(src));
}

console.log(ok ? "\n全部通过" : "\n有失败项");
if (!ok) process.exit(1);