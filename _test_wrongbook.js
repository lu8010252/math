/* 错题本回归测试：站内间隔复练（与心语错题本空间同一套规则）。
 * - 答错入账排期次日复练并产事件；同轮多次提交只计一轮、只产一条事件；
 * - 关卡当场改对不推进排期、不清账；今日复练上限 5、未到期不能刷；
 * - 复练优先同知识点变式；连过两次且一次变式零提示才攻克，
 *   两次带提示 2 天后再练，未通过（放弃/错满3次）清零次日；
 * - 选择题靠排除猜对不记零提示；review 模式不写星级、产 review 事件；
 * - 非关卡模式不写星级；墓碑合并；存量记录补排期。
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

const NAMES = ["dateKeyOf", "addDaysKey", "mergeState", "cleanWrongRec", "wrongKeyOf", "wrongRec",
               "wrongAnswerText", "addWrong", "updateWrongAttempt", "wrongList", "findItemById",
               "reviewItemFor", "dueWrongList", "todayReviewList", "recordReviewResult",
               "wrongAnswer", "labOf", "failReviewItem", "skipQuestion", "nextQuestion",
               "bookNameOf", "wrongChapterIndex", "wrongGroups", "wrongGroupsHtml",
               "wrongItemHtml", "unitById", "viewWrong", "parsePages", "unitPages",
               "bookIdOfUnit", "pageSrc", "viewQuiz", "finishQuiz", "isCorrect", "submitAnswer",
               "scrollQuizFeedback"];
const stubs = "const todayKey = () => dateKeyOf(Date.now()); function markDirty(){} function autoSyncStars(){} function replaceTop(){}" +
              "function toast(){} function bumpToday(){} function render(){} function saveCache(){} function padSyncQ(){}" +
              "function flushWrongEvents(){} let WRONG_ALL_OPEN = false;" +
              "let WRONG_OPEN_GROUPS = new Set();" +
              "const document = { querySelector: function(){ return null; } };";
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
        { id: "q2", q: "10以内加减", a: 0, type: "choice", opts: ["选项甲", "选项乙"], kp: "加法", sol: "解析乙" },
        { id: "q3", q: "4+4=?", a: "8", type: "input", opts: null, kp: "加法", sol: "解析丙", hint: "提示丙", hint2: "提示丙2" },
        { id: "q4", q: "9-4=?", a: "5", type: "input", opts: null, kp: "减法", sol: "解析丁", hint: "提示丁", hint2: "提示丁2" }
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
show("同轮再错保留首答错答", S.wrong.q1.wrongAnswer === "6" && S.wrongEvents[0].wrongAnswer === "6");

/* ---- 2 当场改对不清账（独立/看提示/看解析都一样） ---- */
quiz.items[0].st.val = "5";
api.submitAnswer();
show("当场改对记录仍在", api.wrongList().length === 1);
show("当场改对不标已订正", !S.wrong.q1.fixed && !S.wrong.q1.legacyFixed);
show("订正答对不覆盖首答错答", S.wrong.q1.wrongAnswer === "6" && S.wrongEvents[0].wrongAnswer === "6",
     S.wrong.q1.wrongAnswer);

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
  sol: "解析甲", kp: "加法", lab: "lab-1", times: 2, wrongAnswer: "6", hintUsed: true, ts: 1,
  consecutivePasses: 0, mastered: false, nextReviewDate: "2999-01-01", reviews: [], lastReviewAt: 0 } };
let html = api.viewWrong();
show("收集箱能看到题", html.indexOf("2+3=?") >= 0);
show("收集箱按册和章节分组", html.indexOf("四年级上册 · 一 两、三位数除以两位数") >= 0);
show("错题页说明站内复练规则", html.indexOf("连过两次") >= 0 && html.indexOf("去 Muse") < 0);
show("错题页显示今日待复练计数", html.indexOf("今日待复练") >= 0);
show("收集箱不摆正确答案", html.indexOf("正确答案") < 0);
show("收集箱不摆解析", html.indexOf("解析甲") < 0);
show("收集箱无重做/看解析/移除/清空按钮",
     ["redo-", "reveal-wrong", "drop-wrong", "clear-wrong", "sub-wrong"].every(t => html.indexOf(t) < 0));
show("未到期不出现在今日复练", html.indexOf("开始今日复练") < 0);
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
show("首页计数是今日待复练口径", grab("viewHome").indexOf("今日待复练") >= 0);
show("设置页计数是已收集口径", grab("viewMe").indexOf("已收集错题") >= 0);
show("设置页无清空错题按钮", grab("viewMe").indexOf("clear-wrong") < 0);
show("结算页文案已收进错题本", grab("viewResult").indexOf("已收进错题本") >= 0);
show("结算页无重做错题入口", grab("viewResult").indexOf("redo-") < 0);
show("答题页不再有订正成功清账文案", grab("viewQuiz").indexOf("订正成功") < 0);

/* ---- 10 排期入账与今日复练 ---- */
const TODAY = api.dateKeyOf(Date.now());
const TOMORROW = api.addDaysKey(TODAY, 1);
function dueRec(id, extra) {
  return Object.assign({ id: id, uid: "u1-1", q: "2+3=?", a: "5", type: "input", opts: null,
    sol: "解析甲", kp: "加法", times: 1, wrongAnswer: "6", ts: Date.now(),
    lastWrongAt: Date.now(), consecutivePasses: 0, mastered: false,
    nextReviewDate: TODAY, reviews: [], lastReviewAt: 0 }, extra || {});
}
function reviewQuiz(item) {
  item.st = { val: "", choice: null, attempts: 0, wrong: 0, done: false, failed: false,
              firstOk: false, hint: 0, revealed: false, reviewHintLevel: null };
  quiz.items = [item]; quiz.idx = 0; quiz.mode = "review"; quiz.uid = item.uid || "u1-1"; quiz.result = null;
  return item;
}
resetState();
quizItem("q1", { val: "6" });
api.submitAnswer();
show("新答错排期次日复练", S.wrong.q1.nextReviewDate === TOMORROW && S.wrong.q1.consecutivePasses === 0 &&
     S.wrong.q1.mastered === false, S.wrong.q1.nextReviewDate);
show("未到期不进今日复练", api.todayReviewList().length === 0);
quiz.items[0].st.val = "5";
api.submitAnswer();   // 关卡当场改对
show("关卡当场改对不推进排期", S.wrong.q1.nextReviewDate === TOMORROW &&
     S.wrong.q1.consecutivePasses === 0 && (S.wrong.q1.reviews || []).length === 0);

resetState();
for (let i = 1; i <= 7; i++) S.wrong["w" + i] = dueRec("w" + i, { kp: "加法" });
show("今日复练上限 5 道", api.todayReviewList().length === 5 && api.dueWrongList().length === 7);
S.wrong.w1.nextReviewDate = TOMORROW;
show("未到期不能提前刷", api.dueWrongList().every(w => w.id !== "w1"));

/* 变式优先；gone 无变式不进今日 */
resetState();
S.wrong.q1 = dueRec("q1");
let rit = api.reviewItemFor(S.wrong.q1);
show("复练优先同知识点变式", rit && rit.isVariant === true && rit.id !== "q1" && rit.reviewFor === "q1",
     rit && rit.id);
S.wrong = { g1: dueRec("g1", { kp: "不存在的知识点", gone: true }) };
show("gone 且无变式不进今日复练", api.todayReviewList().length === 0 && api.reviewItemFor(S.wrong.g1) === null);

/* ---- 11 复练判定与排期推进 ---- */
resetState();
S.wrong.q1 = dueRec("q1");
rit = reviewQuiz(api.reviewItemFor(S.wrong.q1));   // 变式 q3，答案 8
rit.st.val = String(rit.a);
api.submitAnswer();
show("变式零提示通过记 0 级", rit.st.reviewHintLevel === 0 && S.wrong.q1.consecutivePasses === 1);
show("通过一次 3 天后再练", S.wrong.q1.nextReviewDate === api.addDaysKey(TODAY, 3), S.wrong.q1.nextReviewDate);
show("复练产 review 事件", S.wrongEvents.length === 1 && S.wrongEvents[0].type === "review" &&
     S.wrongEvents[0].qid === "q1" && S.wrongEvents[0].result === "pass" &&
     S.wrongEvents[0].hintLevel === 0 && S.wrongEvents[0].isVariant === true);
show("同日不能重复推进同一条",
     api.recordReviewResult(rit, "pass", 0) === null && S.wrong.q1.consecutivePasses === 1);
/* 模拟 3 天后第二次复练：变式轮换到 q2（选择题），独立做对 */
S.wrong.q1.lastReviewAt = 0; S.wrong.q1.nextReviewDate = TODAY;
rit = reviewQuiz(api.reviewItemFor(S.wrong.q1));
if (rit.type === "choice") rit.st.choice = rit.a; else rit.st.val = String(rit.a);
api.submitAnswer();
show("连过两次且一次变式零提示攻克", S.wrong.q1.mastered === true && S.wrong.q1.nextReviewDate === null);
show("已攻克不进今日复练", api.todayReviewList().length === 0);

/* 两次都带提示不攻克，2 天后再练 */
resetState();
S.wrong.q1 = dueRec("q1");
rit = reviewQuiz(api.reviewItemFor(S.wrong.q1));
rit.st.hint = 1; rit.st.val = String(rit.a);
api.submitAnswer();
show("看提示通过记 1 级", rit.st.reviewHintLevel === 1 && S.wrong.q1.consecutivePasses === 1);
S.wrong.q1.lastReviewAt = 0; S.wrong.q1.nextReviewDate = TODAY;
rit = reviewQuiz(api.reviewItemFor(S.wrong.q1));
rit.st.hint = 2;
if (rit.type === "choice") rit.st.choice = rit.a; else rit.st.val = String(rit.a);
api.submitAnswer();
show("再提示通过记 2 级", rit.st.reviewHintLevel === 2);
show("连过两次都带提示不攻克", S.wrong.q1.mastered === false &&
     S.wrong.q1.nextReviewDate === api.addDaysKey(TODAY, 2), S.wrong.q1.nextReviewDate);

/* 未通过：放弃与错满 3 次 */
resetState();
S.wrong.q1 = dueRec("q1", { consecutivePasses: 1 });
rit = reviewQuiz(api.reviewItemFor(S.wrong.q1));
api.failReviewItem(rit, rit.st);
show("放弃判未通过清零次日", S.wrong.q1.consecutivePasses === 0 &&
     S.wrong.q1.nextReviewDate === TOMORROW && rit.st.failed === true);
show("未通过也产 review 事件", S.wrongEvents.some(e => e.type === "review" && e.result === "fail"));

resetState();
S.wrong.q1 = dueRec("q1");
rit = reviewQuiz(api.reviewItemFor(S.wrong.q1));
for (let i = 0; i < 3; i++) {
  if (rit.type === "choice") rit.st.choice = (rit.a + 1) % rit.opts.length;
  else rit.st.val = "999";
  api.submitAnswer();
}
show("错满 3 次自动判未通过", rit.st.failed === true && S.wrong.q1.consecutivePasses === 0 &&
     S.wrong.q1.nextReviewDate === TOMORROW);

/* 选择题靠排除猜对不记零提示；看解析记 3 级 */
resetState();
S.wrong.q4 = dueRec("q4", { q: "9-4=?", a: "5", kp: "减法", sol: "解析丁" });
rit = reviewQuiz({ id: "q2", uid: "u1-1", q: "10以内加减", a: 0, type: "choice",
  opts: ["选项甲", "选项乙"], kp: "加法", sol: "解析乙", hint: "提示乙", hint2: "提示乙2",
  reviewFor: "q4", variantQid: "q2", isVariant: true });
rit.st.choice = 1; api.submitAnswer();      // 先错一次排除
rit.st.choice = 0; api.submitAnswer();      // 再猜对
show("选择题排除猜对至少记 1 级", rit.st.reviewHintLevel === 1, String(rit.st.reviewHintLevel));
show("猜对简史注明错后改对", (S.wrong.q4.reviews || []).some(r => r.note === "错后改对"));

resetState();
S.wrong.q1 = dueRec("q1");
rit = reviewQuiz(api.reviewItemFor(S.wrong.q1));
rit.st.revealed = true; rit.st.val = String(rit.a);
api.submitAnswer();
show("看解析后通过记 3 级", rit.st.reviewHintLevel === 3);

/* review 模式不写星级；已攻克再答错重新激活 */
resetState();
S.wrong.q1 = dueRec("q1");
rit = reviewQuiz(api.reviewItemFor(S.wrong.q1));
rit.st.val = String(rit.a);
api.submitAnswer();
api.finishQuiz();
show("review 模式不写关卡星级", Object.keys(S.units).length === 0);
show("review 结算带复练摘要", !!quiz.result.reviewSummary && quiz.result.reviewSummary[0].pass === true);
S.wrong.q1.mastered = true; S.wrong.q1.nextReviewDate = null; S.wrong.q1.consecutivePasses = 2;
quizItem("q1", { val: "6" });
api.submitAnswer();
show("已攻克再答错重新激活次日复练", S.wrong.q1.mastered === false &&
     S.wrong.q1.consecutivePasses === 0 && S.wrong.q1.nextReviewDate === TOMORROW);

/* ---- 12 存量补排期与合并 ---- */
resetState();
S.wrong = { q1: { id: "q1", uid: "u1-1", q: "2+3=?", a: "5", type: "input", opts: null,
  sol: "解析甲", kp: "加法", times: 1, fixed: true, ts: Date.now() - 86400000,
  lastWrongAt: Date.now() - 86400000 } };
const legacyDue = api.todayReviewList();
show("存量记录补排期并到期", legacyDue.length === 1 && S.wrong.q1.legacyFixed === true &&
     S.wrong.q1.nextReviewDate === TODAY, S.wrong.q1.nextReviewDate);
const mergedReviews = api.mergeState(
  { units: {}, wrong: { q1: dueRec("q1", { ts: 1000, consecutivePasses: 1,
      reviews: [{ date: "2026-12-20", ts: 1000, result: "pass", hintLevel: 0, isVariant: true, variantQid: "q3" }] }) },
    wrongEvents: [], wrongResetAt: 0, stats: { days: {} }, ts: 1000 },
  { units: {}, wrong: { q1: dueRec("q1", { ts: 2000, consecutivePasses: 0,
      nextReviewDate: TOMORROW,
      reviews: [{ date: "2026-12-20", ts: 1000, result: "pass", hintLevel: 0, isVariant: true, variantQid: "q3" },
                { date: "2026-12-23", ts: 2000, result: "fail", hintLevel: 1, isVariant: true, variantQid: "q2" }] }) },
    wrongEvents: [], wrongResetAt: 0, stats: { days: {} }, ts: 2000 });
show("合并排期以较新记录为准", mergedReviews.wrong.q1.consecutivePasses === 0 &&
     mergedReviews.wrong.q1.nextReviewDate === TOMORROW);
show("合并 reviews 去重保留两条", mergedReviews.wrong.q1.reviews.length === 2);
show("复练提示按钮从开始可用", grab("viewQuiz").indexOf('quiz.mode === "review"') >= 0);
show("错题页有开始今日复练入口", grab("viewWrong").indexOf("review-start") >= 0);
show("错题页无删除清空入口",
     ["drop-wrong", "clear-wrong", "reveal-wrong"].every(t => grab("viewWrong").indexOf(t) < 0));


/* ---- 13 先跳过出口（不卡死） ---- */
resetState();
quizItem("q1", { val: "6" });
quiz.items.push({ id: "q4", uid: "u1-1", q: "9-4=?", a: "5", type: "input", opts: null,
  kp: "减法", sol: "解析丁", hint: "提示丁", hint2: "提示丁2",
  st: { val: "", choice: null, attempts: 0, wrong: 0, done: false, firstOk: false, hint: 0, revealed: false } });
api.submitAnswer();                    // 错 1 次
show("错 1 次还不能跳过", (() => { const i0 = quiz.idx; api.skipQuestion(); return quiz.idx === i0; })());
quiz.items[0].st.val = "7";
api.submitAnswer();                    // 错 2 次
api.skipQuestion();
show("关卡错 2 次可跳过进下一题", quiz.idx === 1);
show("跳过后错题已入账次日复练", S.wrong.q1.nextReviewDate === TOMORROW && S.wrong.q1.times === 1);
show("跳过只产一条错题事件", S.wrongEvents.filter(e => e.type === "wrong").length === 1);
quiz.items[1].st.val = "5";
api.submitAnswer();
api.finishQuiz();
show("跳过计入本关错题", quiz.result.wrongIds.indexOf("q1") >= 0);
show("跳过不影响一次答对数", quiz.result.firstOk === 1);

resetState();
S.wrong.q1 = dueRec("q1", { consecutivePasses: 1 });
rit = reviewQuiz(api.reviewItemFor(S.wrong.q1));
rit.st.val = "999"; api.submitAnswer();
rit.st.val = "998"; api.submitAnswer();   // 复练错 2 次
api.skipQuestion();
show("复练跳过记未通过清零次日", S.wrong.q1.consecutivePasses === 0 &&
     S.wrong.q1.nextReviewDate === TOMORROW && rit.st.failed === true && rit.st.skipped === true);
show("复练跳过产 fail 事件", S.wrongEvents.some(e => e.type === "review" && e.result === "fail"));
show("答题页有先跳过出口", grab("viewQuiz").indexOf("skip-question") >= 0);


console.log(ok ? "ALL PASS" : "HAS FAILURE");
process.exit(ok ? 0 : 1);
