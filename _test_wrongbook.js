/* 错题收集箱回归测试：网站只收集、不判掌握。
 * - 答错收进收集箱并产一条事件；同轮多次提交只计一轮、只产一条事件；
 * - 当场改对（无论看没看提示/解析）都不移除记录、不标已订正；
 * - 收集箱只读：无重做/看解析/移除/清空/已订正区，不摆答案；
 * - 非关卡模式（random）不写关卡星级；结算页只数本轮答错的题；
 * - 家长重置墓碑让旧记录/旧事件合并不回来；事件队列按 eventId 去重；
 * - 旧版 fixed/helped 转 legacy* 保留，不再清账。
 *
 * 直接从 web/index.html 里抠出真实函数来跑，测的就是线上那份代码。
 * 用法：node _test_wrongbook.js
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
const escLine = (src.match(/^const esc = .*$/m) || [null])[0];
if (!escLine) throw new Error("页面里找不到 esc");

const NAMES = ["mergeState", "cleanWrongRec", "wrongKeyOf", "wrongRec", "wrongAnswerText",
               "addWrong", "updateWrongAttempt", "wrongList", "wrongAnswer", "labOf",
               "bookNameOf", "wrongChapterIndex", "wrongGroups", "wrongGroupsHtml",
               "wrongItemHtml", "unitById", "viewWrong", "parsePages", "unitPages",
               "bookIdOfUnit", "pageSrc", "viewQuiz", "finishQuiz", "isCorrect", "submitAnswer"];
const stubs = "function markDirty(){} function autoSyncStars(){} function replaceTop(){}" +
              "function toast(){} function bumpToday(){} function render(){} function saveCache(){}" +
              "function flushWrongEvents(){} let WRONG_ALL_OPEN = false;" +
              "let WRONG_OPEN_GROUPS = new Set();";
const code = escLine + "\n" + stubs + "\n" + NAMES.map(grab).join("\n") + "\n" +
             "return {" + NAMES.join(",") + "};";

let S = { units: {}, wrong: {}, wrongEvents: [], wrongResetAt: 0, stats: { days: {} }, ts: 0 };
const DB = {
  meta: { labs: [{ id: "lab-1", title: "拆一拆" }] },
  books: [{
    id: "up", name: "四年级上册", units: [{
      id: "u1-1", name: "整十数除法口算", chapter: "一 两、三位数除以两位数", pages: "P2",
      items: [
        { id: "q1", q: "2+3=?", a: "5", type: "input", opts: null, kp: "加法", sol: "解析甲", lab: "lab-1" },
        { id: "q2", q: "10以内加减", a: 0, type: "choice", opts: ["选项甲", "选项乙"], kp: "加法", sol: "解析乙" }
      ]
    }]
  }]
};
const BOOK_MAX = { up: 114 };
const PAD = { open: false };
const quiz = { uid: "u1-1", title: "第1单元", mode: "unit", idx: 0, result: null, items: [] };
const api = new Function("S", "DB", "quiz", "PAD", "BOOK_MAX", code)(S, DB, quiz, PAD, BOOK_MAX);

function resetState() {
  S.units = {}; S.wrong = {}; S.wrongEvents = []; S.wrongResetAt = 0; S.ts = 0;
}
function quizItem(id, st) {
  const base = id === "q2"
    ? { id: "q2", uid: "u1-1", q: "10以内加减", a: 0, type: "choice", opts: ["选项甲", "选项乙"], kp: "加法", sol: "解析乙", hint: "提示乙", hint2: "提示乙2" }
    : { id: "q1", uid: "u1-1", q: "2+3=?", a: "5", type: "input", opts: null, kp: "加法", sol: "解析甲", hint: "提示甲", hint2: "提示甲2" };
  base.st = Object.assign({ val: "", choice: null, attempts: 0, wrong: 0, done: false, firstOk: false, hint: 0, revealed: false }, st || {});
  quiz.items = [base]; quiz.idx = 0; quiz.mode = "unit"; quiz.uid = "u1-1"; quiz.result = null;
  return base;
}

/* ---- 1 答错收集：错答/轮次/事件 ---- */
resetState();
quizItem("q1", { val: "6" });
api.submitAnswer();
show("答错后进收集箱", api.wrongList().length === 1);
show("记录孩子错答", S.wrong.q1.wrongAnswer === "6", S.wrong.q1.wrongAnswer);
show("答错计一轮", S.wrong.q1.times === 1);
show("有首次/最近答错时间", !!S.wrong.q1.firstWrongAt && !!S.wrong.q1.lastWrongAt);
show("产一条错题事件", S.wrongEvents.length === 1 && S.wrongEvents[0].type === "wrong" &&
     S.wrongEvents[0].qid === "q1" && S.wrongEvents[0].wrongAnswer === "6" && !!S.wrongEvents[0].eventId);

quiz.items[0].st.val = "7";
api.submitAnswer();   // 同轮第二次提交
show("同轮再错不重复计轮", S.wrong.q1.times === 1, String(S.wrong.q1.times));
show("同轮再错不产新事件", S.wrongEvents.length === 1);
show("同轮再错更新错答", S.wrong.q1.wrongAnswer === "7" && S.wrongEvents[0].wrongAnswer === "7");

/* ---- 2 当场改对不清账（独立/看提示/看解析都一样） ---- */
quiz.items[0].st.val = "5";
api.submitAnswer();
show("当场改对记录仍在", api.wrongList().length === 1);
show("当场改对不标已订正", !S.wrong.q1.fixed && !S.wrong.q1.legacyFixed);

resetState();
quizItem("q1", { val: "6" });
api.submitAnswer();
quiz.items[0].st.hint = 1;
api.updateWrongAttempt(quiz.items[0], quiz.items[0].st);
quiz.items[0].st.val = "5";
api.submitAnswer();
show("看提示后答对记录仍在", api.wrongList().length === 1);
show("用过提示记在记录和事件上", S.wrong.q1.hintUsed === true && S.wrongEvents[0].hintUsed === true);

resetState();
quizItem("q1", { val: "6" });
api.submitAnswer();
quiz.items[0].st.revealed = true;
api.updateWrongAttempt(quiz.items[0], quiz.items[0].st);
quiz.items[0].st.val = "5";
api.submitAnswer();
show("看解析后答对记录仍在", api.wrongList().length === 1);
show("看过解析记在记录和事件上", S.wrong.q1.revealed === true && S.wrongEvents[0].revealed === true);

/* ---- 3 选择题错答存选项文本；新一轮再错计第二轮 ---- */
resetState();
quizItem("q2", { choice: 1 });
api.submitAnswer();
show("选择题错答存选项文本", S.wrong.q2.wrongAnswer === "选项乙", S.wrong.q2.wrongAnswer);
quizItem("q2", { choice: 1 });   // 新的一轮
api.submitAnswer();
show("新一轮再错计第二轮", S.wrong.q2.times === 2, String(S.wrong.q2.times));
show("新一轮再错产第二条事件", S.wrongEvents.length === 2 &&
     S.wrongEvents[0].eventId !== S.wrongEvents[1].eventId);
show("再错不新增重复记录", Object.keys(S.wrong).length === 1);

/* ---- 4 题目搬家后仍收进同一条 ---- */
resetState();
S.wrong = { "old-q9": { id: "q2", uid: "u1-1", q: "10以内加减", a: 0, type: "choice",
  opts: ["选项甲", "选项乙"], sol: "解析乙", kp: "加法", live: "q2", times: 1, ts: 1 } };
quizItem("q2", { choice: 1 });
api.submitAnswer();
show("题目搬家后不新增重复记录", Object.keys(S.wrong).length === 1);
show("题目搬家后轮次累加到旧记录", S.wrong["old-q9"].times === 2);

/* ---- 5 收集箱只读 ---- */
resetState();
S.wrong = { q1: { id: "q1", uid: "u1-1", q: "2+3=?", a: "5", type: "input", opts: null,
  sol: "解析甲", kp: "加法", lab: "lab-1", times: 2, wrongAnswer: "6", hintUsed: true, ts: 1 } };
let html = api.viewWrong();
show("收集箱能看到题", html.indexOf("2+3=?") >= 0);
show("收集箱按册和章节分组", html.indexOf("四年级上册 · 一 两、三位数除以两位数") >= 0);
show("收集箱说明去 Muse 复练", html.indexOf("已收进心语错题本，去 Muse 里复练") >= 0);
show("收集箱显示已收集计数", html.indexOf("1 题已收集") >= 0);
show("收集箱不摆正确答案", html.indexOf("正确答案") < 0);
show("收集箱不摆解析", html.indexOf("解析甲") < 0);
show("收集箱无重做/看解析/移除/清空按钮",
     ["redo-", "reveal-wrong", "drop-wrong", "clear-wrong", "sub-wrong"].every(t => html.indexOf(t) < 0));
show("收集箱无已订正区", html.indexOf("已订正") < 0);
show("收集箱保留见理实验入口", html.indexOf("动手拆一拆") >= 0);

/* ---- 6 旧版 fixed/helped 不清账 ---- */
resetState();
S.wrong = { q1: { id: "q1", uid: "u1-1", q: "2+3=?", a: "5", type: "input", opts: null,
  sol: "解析甲", kp: "加法", times: 1, fixed: true, helped: true, ts: 1 } };
const mergedLegacy = api.mergeState(S, { units: {}, wrong: {}, wrongEvents: [], wrongResetAt: 0, stats: { days: {} }, ts: 0 });
show("旧已订正记录仍作为已收集保留", Object.keys(mergedLegacy.wrong).length === 1);
show("旧 fixed 转 legacyFixed", mergedLegacy.wrong.q1.legacyFixed === true && !mergedLegacy.wrong.q1.fixed);
show("旧 helped 转 legacyHelped", mergedLegacy.wrong.q1.legacyHelped === true && !mergedLegacy.wrong.q1.helped);

/* ---- 7 墓碑与事件队列合并 ---- */
const oldState = { units: {}, wrong: { q1: { id: "q1", times: 1, ts: 1000 } },
  wrongEvents: [{ eventId: "e1", type: "wrong", qid: "q1", ts: 1000 }],
  wrongResetAt: 0, stats: { days: {} }, ts: 1000 };
const resetStateIn = { units: {}, wrong: {}, wrongEvents: [], wrongResetAt: 2000,
  stats: { days: {} }, ts: 2000 };
const afterReset = api.mergeState(oldState, resetStateIn);
show("重置后旧记录合并不回来", Object.keys(afterReset.wrong).length === 0);
show("重置后旧事件合并不回来", afterReset.wrongEvents.length === 0);
show("墓碑保留", afterReset.wrongResetAt === 2000);
const dupQueue = api.mergeState(
  { units: {}, wrong: {}, wrongEvents: [{ eventId: "e9", ts: 3000 }], wrongResetAt: 0, stats: { days: {} }, ts: 0 },
  { units: {}, wrong: {}, wrongEvents: [{ eventId: "e9", ts: 3000 }, { eventId: "e10", ts: 3001 }], wrongResetAt: 0, stats: { days: {} }, ts: 0 });
show("事件队列按 eventId 去重", dupQueue.wrongEvents.length === 2);

/* ---- 8 结算：只数本轮答错；非关卡不写星级 ---- */
resetState();
quiz.items = [
  { id: "q1", st: { firstOk: false, wrong: 1, done: true } },   // 错过，当场改对
  { id: "q2", st: { firstOk: true, wrong: 0, done: true } },
  { id: "q3", st: { firstOk: true, wrong: 0, done: true } }
];
quiz.mode = "unit"; quiz.uid = "u1-1"; quiz.result = null;
api.finishQuiz();
show("当场改对仍算本关错题", quiz.result.wrongIds.indexOf("q1") >= 0, JSON.stringify(quiz.result.wrongIds));
show("没错的题不算本关错题", quiz.result.wrongIds.indexOf("q2") < 0);
show("关卡模式写星级", (S.units["u1-1"] || {}).stars >= 1);

resetState();
quiz.items = [{ id: "q1", st: { firstOk: true, wrong: 0, done: true } }];
quiz.mode = "random"; quiz.uid = "__random__"; quiz.result = null;
api.finishQuiz();
show("随机模式不写关卡星级", !S.units["__random__"] && Object.keys(S.units).length === 0);

/* ---- 9 页面源码口径 ---- */
show("首页计数是已收集口径", grab("viewHome").indexOf("已收集错题") >= 0);
show("设置页计数是已收集口径", grab("viewMe").indexOf("已收集错题") >= 0);
show("设置页无清空错题按钮", grab("viewMe").indexOf("clear-wrong") < 0);
show("结算页文案已收进心语错题本", grab("viewResult").indexOf("已收进心语错题本") >= 0);
show("结算页无重做错题入口", grab("viewResult").indexOf("redo-") < 0);
show("答题页不再有订正成功清账文案", grab("viewQuiz").indexOf("订正成功") < 0);

console.log(ok ? "ALL PASS" : "HAS FAILURE");
process.exit(ok ? 0 : 1);
