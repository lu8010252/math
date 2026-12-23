/* 错题本回归测试：做对了就从「待订正」消失；订正过的题留在「已订正」里能翻出来；
 * 答案只在做对后给；题目搬家后也能订正。
 *
 * 直接从 web/index.html 里抠出真实的那几个函数来跑，测的就是线上那份代码，
 * 不用起服务、不用浏览器。
 *
 * 用法：
 *     node _test_wrongbook.js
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
/* 抠出某个 act 分支的源码（点击处理在一个大函数里） */
function grabBranch(tag) {
  const at = src.indexOf('if (act === "' + tag + '")');
  if (at < 0) throw new Error("页面里找不到分支 " + tag);
  const next = src.indexOf('if (act === "', at + 10);
  return src.slice(at, next < 0 ? src.length : next);
}
const escLine = (src.match(/^const esc = .*$/m) || [null])[0];
if (!escLine) throw new Error("页面里找不到 esc");

const NAMES = ["wrongKeyOf", "wrongRec", "addWrong", "fixWrong", "markHelped", "wrongList", "wrongItemHtml",
               "bookNameOf", "wrongChapterIndex", "wrongGroups", "wrongGroupsHtml",
               "wrongAnswer", "labOf", "substituteFor", "unitById", "viewWrong", "findItem",
               "parsePages", "unitPages", "bookIdOfUnit", "pageSrc", "viewQuiz", "finishQuiz",
               "isCorrect", "submitAnswer"];
const stubs = "function markDirty(){} function autoSyncStars(){} function replaceTop(){}" +
              "function toast(){} function bumpToday(){} function render(){} let WRONG_FIXED_OPEN = false;" +
              "let WRONG_ALL_OPEN = false; let WRONG_OPEN_GROUPS = new Set();";
const code = escLine + "\n" + stubs + "\n" + NAMES.map(grab).join("\n") + "\n" +
             "return {" + NAMES.join(",") + "};";

let S = { units: {}, wrong: {}, stats: { days: {} }, ts: 0 };
const DB = {
  meta: { labs: [{ id: "lab-1", title: "拆一拆" }] },
  books: [{
    id: "up", name: "四年级上册", units: [{
      id: "u1-1", name: "整十数除法口算", chapter: "一 两、三位数除以两位数", pages: "P2",
      items: [
        { id: "q1", q: "2+3=?", a: "答案甲", type: "input", opts: null, kp: "加法", sol: "解析甲：先算 2+3", lab: "lab-1" },
        { id: "q2", q: "10以内加减", a: 0, type: "choice", opts: ["选项甲", "选项乙"], kp: "加法", sol: "解析乙：比一比" }
      ]
    }]
  }]
};
const BOOK_MAX = { up: 114 };
const PAD = { open: false };
const quiz = {
  uid: "u1-1", title: "第1单元", mode: "unit", idx: 0, result: null,
  items: [{
    id: "q1", q: "2+3=?", a: "答案甲", type: "input", opts: null, kp: "加法",
    sol: "解析甲：先算 2+3", hint: "提示甲", hint2: "提示甲2",
    st: { val: "", choice: null, attempts: 0, wrong: 0, done: false, firstOk: false, hint: 0, revealed: false }
  }]
};
const api = new Function("S", "DB", "quiz", "PAD", "BOOK_MAX", code)(S, DB, quiz, PAD, BOOK_MAX);

/* 错题本页面上"待订正"那一段（已订正区在 <details> 之后） */
function pendingPart(html) { return html.split("<details")[0]; }

/* ---- 1 做对了就从待订正里消失，但记录还在、还能翻出来 ---- */
S.wrong = {
  q1: { id: "q1", uid: "u1-1", q: "2+3=?", a: "答案甲", type: "input", opts: null, sol: "解析甲：先算 2+3",
        kp: "加法", lab: "lab-1", times: 1, fixed: false, gone: false, ts: 1 }
};
let html = api.viewWrong();
show("订正前错题本里能看到这道题", html.indexOf("2+3=?") >= 0);
show("订正前显示 1 题待订正", html.indexOf("1 题待订正") >= 0);
show("错题按册和章节分组", html.indexOf("四年级上册 · 一 两、三位数除以两位数") >= 0, html.slice(0, 120));
show("分组标题带题数", html.indexOf("（1 题）") >= 0);
show("有展开全部的按钮", html.indexOf("展开全部") >= 0);
show("分组默认收起", html.indexOf("<details") >= 0 && html.indexOf("data-gkey") >= 0);

api.fixWrong("q1");                       // 孩子答对了
html = api.viewWrong();
show("订正后待订正区不再有这道题", pendingPart(html).indexOf("2+3=?") < 0);
show("订正后待订正计数归 0", html.indexOf("0 题待订正") >= 0);
show("待订正列表清空", api.wrongList(true).length === 0);
show("已订正的记录留在历史里", api.wrongList(false).length === 1);
show("订正后的题还能在「已订正」里翻出来", html.indexOf("已订正 1 道") >= 0 && html.indexOf("2+3=?") >= 0);
show("订正后的题标了已订正", html.indexOf("，已订正") >= 0);

/* ---- 2 错题本里不给答案，只给解析 ---- */
S.wrong = {
  q1: { id: "q1", uid: "u1-1", q: "2+3=?", a: "答案甲", type: "input", opts: null, sol: "解析甲：先算 2+3",
        kp: "加法", lab: "lab-1", times: 2, fixed: false, gone: false, ts: 1 }
};
html = api.viewWrong();
show("错题本里不出现「正确答案」", html.indexOf("正确答案") < 0);
show("错题本里不出现答案本身", html.indexOf("答案甲") < 0);
show("错题本里保留错了几次", html.indexOf("已错 2 次") >= 0);
show("没点看解析时不出现解析", html.indexOf("解析甲") < 0);

S.wrong.q1._show = true;                  // 点了「看解析」
html = api.viewWrong();
show("点「看解析」后给出解析", html.indexOf("解析甲") >= 0);
show("点「看解析」后仍然不给答案", html.indexOf("答案甲") < 0);

/* ---- 3 答案只在做对之后给 ---- */
quiz.items[0].st = { val: "", choice: null, attempts: 0, wrong: 0, done: false, firstOk: false, hint: 0, revealed: false };
html = api.viewQuiz();
show("还没作答时不出现答案", html.indexOf("正确答案") < 0);

quiz.items[0].st.wrong = 2;               // 错两次
html = api.viewQuiz();
show("错两次时仍然不给答案", html.indexOf("正确答案") < 0);
show("错两次时引导去看解析", html.indexOf("看解析") >= 0 && html.indexOf("看答案") < 0);

quiz.items[0].st.done = true;             // 做对了
quiz.items[0].st.firstOk = true;
html = api.viewQuiz();
show("做对后给出正确答案", html.indexOf("正确答案：") >= 0);
show("做对后给出答案本身", html.indexOf("答案甲") >= 0);
show("做对后给出解析", html.indexOf("解析甲") >= 0);

/* ---- 4 结算页别再谎称"已收进错题本" ---- */
S.wrong = {
  q1: { id: "q1", uid: "u1-1", q: "2+3=?", a: "答案甲", type: "input", opts: null, sol: "解析甲：先算 2+3",
        kp: "加法", times: 1, fixed: true, gone: false, ts: 1 },
  q2: { id: "q2", uid: "u1-1", q: "10以内加减", a: 0, type: "choice", opts: ["选项甲", "选项乙"],
        sol: "解析乙：比一比", kp: "加法", times: 1, fixed: false, gone: false, ts: 2 }
};
quiz.items = [
  { id: "q1", st: { firstOk: true, wrong: 1, done: true } },   // 错过一次，当场订正了
  { id: "q2", st: { firstOk: false, wrong: 1, done: false } }  // 还错着，没订正
];
quiz.result = null;
api.finishQuiz();
show("当场订正掉的题不再算进本关错题", quiz.result.wrongIds.indexOf("q1") < 0,
     JSON.stringify(quiz.result.wrongIds));
show("还没订正的题仍然算本关错题", quiz.result.wrongIds.indexOf("q2") >= 0,
     JSON.stringify(quiz.result.wrongIds));

/* ---- 5 题目搬家后（记录键 != 现行题号）也要能订正 ---- */
S.wrong = {
  "old-q9": { id: "q2", uid: "u1-1", q: "10以内加减", a: 0, type: "choice", opts: ["选项甲", "选项乙"],
              sol: "解析乙：比一比", kp: "加法", live: "q2", times: 1, fixed: false, gone: false, ts: 1 }
};
api.fixWrong("q2");                       // 按现行题号答对
show("题目搬家后订正同样生效", S.wrong["old-q9"].fixed === true);
show("题目搬家后也不留在待订正里", api.wrongList(true).length === 0);
html = api.viewWrong();
show("题目搬家后也能在「已订正」里翻出来", html.indexOf("已订正 1 道") >= 0 && html.indexOf("10以内加减") >= 0);

/* ---- 6 再错一次不该多出一条重复记录 ---- */
S.wrong = {
  "old-q9": { id: "q2", uid: "u1-1", q: "10以内加减", a: 0, type: "choice", opts: ["选项甲", "选项乙"],
              sol: "解析乙：比一比", kp: "加法", live: "q2", times: 1, fixed: false, gone: false, ts: 1 }
};
api.addWrong({ id: "q2", q: "10以内加减", a: 0, type: "choice", opts: ["选项甲", "选项乙"], sol: "解析乙：比一比", kp: "加法" }, "u1-1");
show("再错一次不新增重复记录", Object.keys(S.wrong).length === 1, JSON.stringify(Object.keys(S.wrong)));
show("再错一次累计错误次数", S.wrong["old-q9"].times === 2, String(S.wrong["old-q9"].times));
show("再错一次后又回到待订正", api.wrongList(true).length === 1 && S.wrong["old-q9"].fixed === false);

/* ---- 7 题库已移除的题不能重做 ---- */
S.wrong = {
  "ghost": { id: "ghost", uid: "u1-1", q: "已经不在题库里的题", a: 1, type: "input", opts: null,
             sol: "旧解析", kp: "加法", times: 1, fixed: false, gone: true, ts: 1 }
};
show("已移除的题不给出重做入口", api.findItem("ghost") === null);

/* ---- 8 计数与重做只看待订正 ---- */
show("首页待订正计数取的是待订正列表", grab("viewHome").indexOf("wrongList(true)") >= 0);
show("我的设置里错题计数取的是待订正列表", grab("viewMe").indexOf("wrongList(true)") >= 0);
show("错题本页面取的是待订正列表", grab("viewWrong").indexOf("wrongList(true)") >= 0);
show("全部重做只重做待订正的题", grabBranch("redo-all").indexOf("wrongList(true)") >= 0);
show("清空错题本按待订正条数报数", grabBranch("clear-wrong").indexOf("wrongList(true)") >= 0);

/* ---- 9 独立做对才算订正：靠提示/解析订正的仍留在待订正 ---- */
function resetQuizItem(st) {
  quiz.items = [{
    id: "q1", q: "2+3=?", a: "答案甲", type: "input", opts: null, kp: "加法",
    sol: "解析甲：先算 2+3", hint: "提示甲", hint2: "提示甲2", st: st
  }];
}
function rec(extra) {
  return Object.assign({ id: "q1", uid: "u1-1", q: "2+3=?", a: "答案甲", type: "input", opts: null,
    sol: "解析甲：先算 2+3", kp: "加法", times: 1, fixed: false, gone: false, ts: 1 }, extra || {});
}
S.wrong = { q1: rec({ times: 2 }) };
resetQuizItem({ val: "答案甲", choice: null, attempts: 2, wrong: 1, done: false, firstOk: false, hint: 0, revealed: true });
api.submitAnswer();
show("看解析后答对仍留在待订正", api.wrongList(true).length === 1,
     JSON.stringify(api.wrongList(true).map(w => w.id)));
show("看解析订正不算已订正", S.wrong.q1.fixed !== true);
show("看解析订正过的题标了 helped", S.wrong.q1.helped === true);
html = api.viewWrong();
show("错题本里标出看解析订正过", html.indexOf("看解析订正过") >= 0);

S.wrong = { q1: rec() };
resetQuizItem({ val: "答案甲", choice: null, attempts: 2, wrong: 1, done: false, firstOk: false, hint: 1, revealed: false });
api.submitAnswer();
show("看提示后答对仍留在待订正", api.wrongList(true).length === 1);
show("看提示订正过的题标了 helped", S.wrong.q1.helped === true);

S.wrong = { q1: rec() };
resetQuizItem({ val: "答案甲", choice: null, attempts: 1, wrong: 0, done: false, firstOk: false, hint: 0, revealed: false });
api.submitAnswer();
show("独立做对算订正并清账", api.wrongList(true).length === 0);
show("独立做对后不再标看解析订正过", S.wrong.q1.helped !== true);

S.wrong = { q1: rec({ times: 2, helped: true }) };
api.addWrong({ id: "q1", q: "2+3=?", a: "答案甲", type: "input", opts: null, sol: "解析甲：先算 2+3", kp: "加法" }, "u1-1");
show("再答错后清掉看解析订正过标记", S.wrong.q1.helped === false);
show("再答错后仍在待订正", api.wrongList(true).length === 1);

console.log(ok ? "ALL PASS" : "HAS FAILURE");
process.exit(ok ? 0 : 1);
